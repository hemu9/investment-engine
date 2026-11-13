"""TA-1 (TA1_PLAN.md): trustworthy turnaround screen.

    python3 -I -B diagnostics/six_q/ta1/ta1.py stage1      -> ta1_stage1.json (data on disk only)
    python3 -I -B diagnostics/six_q/ta1/ta1.py stage2      -> ta1_output.json (fetches 8-K 5.07 and 13D documents for stage-1 passers)
"""

import datetime as dt
import json
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ / "vm"), str(SQ / "bt1"), str(SQ), str(SQ / "uw1"), str(SQ / "cand"), str(SQ / "an1"), str(SQ.parent / "net_pilot")]
import vm  # noqa: E402
import sixq as s1  # noqa: E402
import sixq3 as s3  # noqa: E402
import sixq4 as s4  # noqa: E402
import bt1  # noqa: E402

T = dt.date(2026, 11, 13)
EXIT = 0.05


def chart_index():
    idx = {}
    for e in s1.manifest():
        if e["http_status"] == 200 and e["source"] == "yahoo" and e["local_file"].endswith(".json"):
            t = e["local_file"].rsplit("/", 1)[1][:-5]
            if e["fetched_at_utc"] > idx.get(t, ("",))[0]:
                idx[t] = (e["fetched_at_utc"], e["local_file"])
    return idx


def latest_close(lf):
    r = json.loads(s1.load_verified(lf))["chart"]["result"][0]
    rows = [(dt.datetime.fromtimestamp(a, s1.NY).date(), c) for a, c in zip(r.get("timestamp") or [], r["indicators"]["quote"][0].get("close") or []) if c is not None]
    return rows[-1] if rows else None


def quarter_series(g, concepts):
    out = {}
    for c in concepts:
        for x in g.get(c, {}).get("units", {}).get("USD", []):
            if x.get("start") and 80 <= (dt.date.fromisoformat(x["end"]) - dt.date.fromisoformat(x["start"])).days <= 100:
                if x["end"] not in out or x["filed"] > out[x["end"]][1]:
                    out.setdefault(x["end"], (x["val"], x["filed"]))
                    if x["filed"] > out[x["end"]][1]:
                        out[x["end"]] = (x["val"], x["filed"])
    return {k: v[0] for k, v in out.items()}


def qmargin_test(g):
    """T2b: operating margin of each of the latest two quarters above the same quarter a year earlier."""
    rev, oi = quarter_series(g, s3.REV), quarter_series(g, ["OperatingIncomeLoss"])
    ends = sorted(set(rev) & set(oi), reverse=True)
    res = []
    for e in ends[:2]:
        ago = next((a for a in ends if 355 <= (dt.date.fromisoformat(e) - dt.date.fromisoformat(a)).days <= 375), None)
        if ago is None or rev[e] <= 0 or rev[ago] <= 0:
            return None, res
        res.append({"end": e, "margin": oi[e] / rev[e], "year_ago": oi[ago] / rev[ago]})
    if len(res) < 2:
        return None, res
    return all(x["margin"] > x["year_ago"] for x in res), res


def diluted_latest(g):
    xs = [x for x in g.get("WeightedAverageNumberOfDilutedSharesOutstanding", {}).get("units", {}).get("shares", [])
          if x.get("start") and 80 <= (dt.date.fromisoformat(x["end"]) - dt.date.fromisoformat(x["start"])).days <= 100]
    if not xs:
        return None, None
    x = max(xs, key=lambda x: (x["end"], x["filed"]))
    return x["val"], x["end"]


def stage1():
    snap = json.loads((SQ / "an1" / "snapshots" / "flags_2026-11-11_am2.json").read_text())["companies"]
    exc = set(s1.excluded()) | set()
    exc_ciks = bt1.excluded_ciks()
    tk = bt1.tickers()
    charts = chart_index()
    br = s1.base_rates()
    cpi = s1.bls_deflator(s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_2015.json"), s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_latest.json"))
    rows, skipped = [], {}
    for k, r in snap.items():
        cik = int(k)
        sic = int(r.get("sic") or 0)
        t = tk.get(cik)
        why = None
        if cik in exc_ciks or (t and t in exc):
            why = "excluded"
        elif 6000 <= sic <= 6999:
            why = "financial or REIT"
        elif not t or t not in charts:
            why = "no ticker or no price on disk"
        elif not s1.has_file(f"data/six_q/raw/sec/companyfacts/CIK{cik:010d}.json"):
            why = "no companyfacts"
        if why:
            skipped[why] = skipped.get(why, 0) + 1
            continue
        cf = json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{cik:010d}.json"))
        g = cf["facts"].get("us-gaap", {})
        try:
            m = vm.metrics(cf, T, sic, None, cpi["deflator_to_2015"], br)
        except Exception as exc_:  # reported, not hidden
            skipped[f"error {type(exc_).__name__}"] = skipped.get(f"error {type(exc_).__name__}", 0) + 1
            continue
        if m.get("status") != "ok":
            skipped["no annual revenue"] = skipped.get("no annual revenue", 0) + 1
            continue
        margins = [y["oc"] / y["rev"] for y in m["years"] if y["oc"] is not None and y["rev"]]
        recent = [y["oc"] / y["rev"] for y in m["years"][:3] if y["oc"] is not None and y["rev"]]
        rev12 = m["ttm"]["rev"]
        o = {"cik": cik, "ticker": t, "name": r.get("name"), "sic": sic, "years_with_margin": len(margins)}
        o["normal_margin"] = statistics.median(margins) if len(margins) >= 6 else None
        o["trough_margin"] = min(recent) if recent else None
        o["ttm_margin"] = m["ttm"]["oc"] / rev12 if m["ttm"]["oc"] is not None and rev12 else None
        q_ok, q = qmargin_test(g)
        o["quarters"] = q
        lc = latest_close(charts[t][1])
        sh, sh_end = diluted_latest(g)
        f = 1.0
        if lc and sh_end:
            for d0, num, den in s4.chart_splits(t):
                if dt.date.fromisoformat(sh_end) < d0 <= lc[0] and s4.clean_ratio(num, den):
                    f *= num / den
        o["price"] = {"date": lc[0].isoformat(), "close": lc[1], "file": charts[t][1]} if lc else None
        o["split_factor"] = f
        mv = lc[1] * f * sh if lc and sh else None
        cash = (vm.inst(g, ["CashAndCashEquivalentsAtCarryingValue"]) or 0) + (vm.inst(g, ["ShortTermInvestments", "MarketableSecuritiesCurrent"]) or 0)
        debt = vm.debt_latest(g) or 0
        o.update({"mv_usd_m": mv and mv / 1e6, "net_debt_usd_m": (debt - cash) / 1e6, "rev12_usd_m": rev12 and rev12 / 1e6})
        normal_oc = o["normal_margin"] * rev12 if o["normal_margin"] and rev12 else None
        o["normal_oc_usd_m"] = normal_oc and normal_oc / 1e6
        o["mult_normal"] = mv / normal_oc if mv and normal_oc and normal_oc > 0 else None
        o["mult_ttm"] = mv / m["ttm"]["oc"] if mv and m["ttm"]["oc"] and m["ttm"]["oc"] > 0 else None
        o["g_base"] = m["g_base"]
        o["base_return_on_normal"] = s1.solve_r(normal_oc, mv, m["g_base"], EXIT)[0] if normal_oc and normal_oc > 0 and mv and m["g_base"] is not None else None
        o["T1"] = o["normal_margin"] is not None and o["normal_margin"] > 0 and o["trough_margin"] is not None and o["trough_margin"] <= o["normal_margin"] - 0.05
        o["T2"] = bool(o["T1"] and o["ttm_margin"] is not None and o["ttm_margin"] >= o["trough_margin"] + 0.03 and q_ok)
        o["T3"] = normal_oc is not None and normal_oc > 0 and (debt - cash) <= 3 * normal_oc
        o["T6"] = o["mult_normal"] is not None and o["mult_normal"] <= 15
        o["stage1"] = o["T1"] and o["T2"] and o["T3"] and o["T6"]
        rows.append(o)
    out = {"plan": "TA1_PLAN.md", "T": T.isoformat(), "skipped": skipped, "counts": {k: sum(1 for r in rows if r[k]) for k in ("T1", "T2", "T3", "T6", "stage1")},
           "evaluated": len(rows), "rows": rows}
    (HERE / "ta1_stage1.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    print("evaluated", len(rows), "skipped", skipped, "counts", out["counts"])
    for r in sorted((r for r in rows if r["stage1"]), key=lambda r: r["mult_normal"]):
        print(f"  {r['ticker']:<6} {r['name'][:30]:<30} normal {r['normal_margin']:.1%} trough {r['trough_margin']:.1%} ttm {r['ttm_margin']:.1%} "
              f"×normal {r['mult_normal']:.1f} ×ttm {r['mult_ttm'] and round(r['mult_ttm'], 1)} netdebt {r['net_debt_usd_m']:,.0f} price {r['price']['date']} base-on-normal {r['base_return_on_normal'] and round(r['base_return_on_normal'], 3)}")




PASSIVE = re.compile(r"vanguard|blackrock|state street|geode|northern trust|charles schwab|invesco|dimensional|index", re.I)
ISSUER = {"CPRI": r"^CAPRI HOLDINGS", "LYB": r"^LYONDELLBASELL", "AAP": r"^ADVANCE AUTO PARTS", "NOV": r"^NOV INC"}


def stage2():
    import io
    import csv
    import zipfile
    import sixq_fetch as f
    import textify
    sys.path.insert(0, str(SQ / "ck1"))
    import ck1
    f.CAPS.update({"sec": 2400})
    s1o = json.loads((HERE / "ta1_stage1.json").read_text())
    cands = [r for r in s1o["rows"] if r["stage1"]]
    out = []
    # 13F (data sets on disk), one pass per quarter
    csv.field_size_limit(10**8)
    f13 = {}
    for q, lf in (("q1", "data/six_q/raw/sec/13f/01mar2026-31may2026_form13f.zip"), ("q2", "data/six_q/raw/sec/13f/dsi_01jun2026-31aug2026_form13f.zip")):
        z = zipfile.ZipFile(io.BytesIO(s1.load_verified(lf)))
        tsv = lambda n: csv.DictReader(io.TextIOWrapper(z.open(n), encoding="utf-8", errors="replace"), delimiter="\t")  # noqa: E731
        per = "31-MAR-2026" if q == "q1" else "30-JUN-2026"
        # TA1-AM-1: EX-1's filing rule (a restatement replaces the original; new-holdings amendments add), not originals only
        allsub = {r["ACCESSION_NUMBER"]: r for r in tsv("SUBMISSION.tsv") if r.get("PERIODOFREPORT", "").upper() == per and r["SUBMISSIONTYPE"].startswith("13F-HR")}
        cover = {r["ACCESSION_NUMBER"]: r for r in tsv("COVERPAGE.tsv") if r["ACCESSION_NUMBER"] in allsub}
        by = {}
        for a, sr in allsub.items():
            cv = cover.get(a, {})
            by.setdefault(sr["CIK"], []).append((sr["FILING_DATE"], a, (cv.get("ISAMENDMENT") or "").upper() == "Y", (cv.get("AMENDMENTTYPE") or "").upper()))
        use = set()
        for cik_, xs in by.items():
            xs.sort(key=lambda x: (x[0][-4:], x[0]))
            rest = [x for x in xs if x[2] and "RESTATEMENT" in x[3]]
            for x in ([rest[-1]] if rest else [x for x in xs if not x[2]][-1:] + [x for x in xs if x[2] and "NEW HOLDINGS" in x[3]]):
                use.add(x[1])
        subs = {a: allsub[a]["CIK"] for a in use}
        names = {a: cover.get(a, {}).get("FILINGMANAGER_NAME", "") for a in use}
        for r in tsv("INFOTABLE.tsv"):
            a = r["ACCESSION_NUMBER"]
            if a not in subs or (r.get("SSHPRNAMTTYPE") or "").upper() != "SH" or (r.get("PUTCALL") or "").strip():
                continue
            for t, rx in ISSUER.items():
                if re.search(rx, r["NAMEOFISSUER"], re.I):
                    d_ = f13.setdefault(t, {}).setdefault(q, {})
                    d_[subs[a]] = (d_.get(subs[a], (0, ""))[0] + float(r["SSHPRNAMT"] or 0), names.get(a, ""))
    for c in cands:
        t, cik = c["ticker"], c["cik"]
        sub = json.loads(s1.load_verified(f"data/six_q/raw/sec/submissions/CIK{cik:010d}.json"))
        rr = sub["filings"]["recent"]
        rows = [(rr["filingDate"][i], rr["form"][i], rr["accessionNumber"][i], rr["primaryDocument"][i], rr["items"][i]) for i in range(len(rr["form"]))]
        # T4a insiders (data sets on disk)
        ck1.CIK, ck1.sub = cik, (lambda s=sub: s)
        ins = ck1.insiders()
        buyers = sorted({o[0] for x in ins["purchase_detail"] for o in x["owners"] if "Officer" in (o[1] or "") or "Director" in (o[1] or "")})
        # T4b 13D
        d13 = []
        for x in rows:
            if x[0] >= "2024-11-13" and "13D" in x[1]:
                doc = x[3].split("/")[-1] if x[3].startswith("xsl") else x[3]
                lf = f"sec/filings/ta1/{t}_13D_{x[2]}_{doc}"
                if not s1.has_file(f"data/six_q/raw/{lf}"):
                    f.CAPS["sec"] = 2400  # an imported module lowers the cap; the project cap is 2,400
                    f._get("sec", f"https://www.sec.gov/Archives/edgar/data/{cik}/{x[2].replace('-', '')}/{doc}", lf, f"{x[1]} {t} {x[0]} (TA-1)", f.SEC_UA, f._excluded_ciks())
                raw = s1.load_verified(f"data/six_q/raw/{lf}").decode("utf-8", "replace")
                nm = re.findall(r"<reportingPersonName>(.*?)</reportingPersonName>", raw)
                p4 = re.search(r"<transactionPurpose>(.*?)</transactionPurpose>", raw, re.S)
                d13.append({"filed": x[0], "form": x[1], "holder": nm[0] if nm else None,
                            "item4": re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", p4.group(1)))[:500] if p4 else None})
        # T4c 13F
        q1, q2 = f13.get(t, {}).get("q1", {}), f13.get(t, {}).get("q2", {})
        active = [k for k in set(q1) | set(q2) if not PASSIVE.search((q2.get(k) or q1.get(k))[1])]
        act_change = sum(q2.get(k, (0,))[0] - q1.get(k, (0,))[0] for k in active)
        f13s = {"holders_q1": len(q1), "holders_q2": len(q2), "shares_q1": sum(v[0] for v in q1.values()), "shares_q2": sum(v[0] for v in q2.values()),
                "active_net_change": act_change,
                "top_active_buyers": sorted(((q2.get(k, (0, ""))[0] - q1.get(k, (0, ""))[0], (q2.get(k) or q1.get(k))[1]) for k in active), reverse=True)[:5],
                "top_active_sellers": sorted(((q2.get(k, (0, ""))[0] - q1.get(k, (0, ""))[0], (q2.get(k) or q1.get(k))[1]) for k in active))[:5]}
        # T5 say-on-pay
        vote = {"parsed": False}
        v = [x for x in rows if x[1] == "8-K" and "5.07" in (x[4] or "").split(",")]
        if v:
            x = max(v)
            lf = f"sec/filings/ta1/{t}_507_{x[0]}.htm"
            if not s1.has_file(f"data/six_q/raw/{lf}"):
                f.CAPS["sec"] = 2400
                f._get("sec", f"https://www.sec.gov/Archives/edgar/data/{cik}/{x[2].replace('-', '')}/{x[3]}", lf, f"8-K 5.07 {t} {x[0]} (TA-1)", f.SEC_UA, f._excluded_ciks())
            tx = re.sub(r"\s+", " ", textify.render(s1.load_verified(f"data/six_q/raw/{lf}")))
            m = re.search(r"(?i)(advisory|non-binding)[^.]{0,250}?compensation", tx)
            if m:
                seg = tx[m.start(): m.start() + 900]
                nums = [int(n.replace(",", "")) for n in re.findall(r"\b\d{1,3}(?:,\d{3}){1,}\b", seg)][:3]
                if len(nums) >= 2 and nums[0] > 0:
                    vote = {"parsed": True, "meeting_8k": x[0], "for": nums[0], "against": nums[1], "for_share": nums[0] / (nums[0] + nums[1]), "quote": seg[:400]}
            vote.setdefault("meeting_8k", x[0])
        trust = {"insider_buyers": len(buyers) >= 1, "activist_13d": bool(d13), "active_13f_adding": act_change > 0}
        revolt = vote.get("parsed") and vote["for_share"] < 0.70
        c2 = {**c, "insiders": {"officer_director_buyers": buyers, "purchases_usd": ins["purchases_usd"], "sales_n": ins["sales_n"], "sales_usd": ins["sales_usd"]},
              "d13": d13, "f13": f13s, "vote": vote, "trust_signals": trust, "revolt": bool(revolt),
              "candidate": any(trust.values()) and not revolt}
        out.append(c2)
        print(t, "buyers", buyers, "13D", [(x["filed"], x["holder"]) for x in d13], "13F active net", round(act_change), "holders", f13s["holders_q1"], "->", f13s["holders_q2"],
              "pay", vote.get("for_share") and round(vote["for_share"], 3), "=> candidate", c2["candidate"])
    (HERE / "ta1_output.json").write_text(json.dumps({"plan": "TA1_PLAN.md", "stage1_counts": s1o["counts"], "stage1_skipped": s1o["skipped"],
                                                     "evaluated": s1o["evaluated"], "companies": out}, indent=1, default=str) + "\n")


if __name__ == "__main__":
    {"stage1": stage1, "stage2": stage2}[sys.argv[1]]()
