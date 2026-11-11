"""CK-1 (CK1_PLAN.md): Check Point (CHKP) underwriting with the single-company 20-F gate exception.

    python3 -I diagnostics/six_q/ck1/ck1.py fetch      20-F document, latest earnings 6-K exhibit, Yahoo chart since 2019
    python3 -I diagnostics/six_q/ck1/ck1.py run        -> ck1_output.json
    python3 -I diagnostics/six_q/ck1/ck1.py extract    -> ck1_extract.json (6-K release keyword sentences)
"""

import datetime as dt
import json
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ / "uw1"), str(SQ / "uw2"), str(SQ.parent / "net_pilot")]
import sixq as s1  # noqa: E402
import sixq3 as s3  # noqa: E402
import sixq4 as s4  # noqa: E402
import sixq_fetch as f  # noqa: E402
import textify  # noqa: E402
import textsplit  # noqa: E402
import uw1  # noqa: E402
import uw2  # noqa: E402
import uw2_checks  # noqa: E402

f.CAPS.update({"sec": 2400, "yahoo": 1300})
T, CIK = "CHKP", 1015922
RUN = dt.date.today()
KW = ["revenues", "Revenues", "deferred revenues", "remaining performance obligations", "cash flow", "repurchase", "repurchased",
      "outlook", "guidance", "expect", "Security subscription", "Products and licenses", "Total revenues", "AI"]


def sub():
    return json.loads(s1.load_verified(f"data/six_q/raw/sec/submissions/CIK{CIK:010d}.json"))


def cf():
    return json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{CIK:010d}.json"))


def annual20f():
    r = json.loads(open(f"data/six_q/raw/sec/submissions/CIK{CIK:010d}.json", "rb").read())["filings"]["recent"]
    i = next(i for i, fm in enumerate(r["form"]) if fm == "20-F")
    return {k: r[k][i] for k in ("accessionNumber", "filingDate", "reportDate", "primaryDocument")}


def fetch():
    exc = f._excluded_ciks()
    a = annual20f()
    lf = f"sec/filings/uw1/{T}_10k.htm"  # the 20-F, stored under UW-1's text path (CK1_PLAN.md)
    if not s1.has_file(f"data/six_q/raw/{lf}"):
        f._get("sec", f"https://www.sec.gov/Archives/edgar/data/{CIK}/{a['accessionNumber'].replace('-', '')}/{a['primaryDocument']}", lf,
               f"20-F {T} {a['filingDate']} (CK-1)", f.SEC_UA, exc)
    r = sub()["filings"]["recent"]
    six = [(r["filingDate"][i], r["accessionNumber"][i]) for i, fm in enumerate(r["form"]) if fm == "6-K"][:2]
    for fd, acc in six:
        li = f"sec/filings/ck1/{T}_6k_{fd}_index.json"
        if not s1.has_file(f"data/six_q/raw/{li}"):
            f._get("sec", f"https://www.sec.gov/Archives/edgar/data/{CIK}/{acc.replace('-', '')}/index.json", li, f"6-K index {T} {fd} (CK-1)", f.SEC_UA, exc)
        items = json.loads(s1.load_verified(f"data/six_q/raw/{li}"))["directory"]["item"]
        ex = [x["name"] for x in items if x["name"].lower().endswith((".htm", ".html")) and re.search(r"ex|exhibit|991|99", x["name"], re.I)
              and "index" not in x["name"].lower()]
        print(fd, acc, "exhibit candidates:", ex)
        if len(ex) != 1:
            print("   not a single clear exhibit; nothing guessed")
            continue
        le = f"sec/filings/ck1/{T}_6k_{fd}_ex.htm"
        if not s1.has_file(f"data/six_q/raw/{le}"):
            f._get("sec", f"https://www.sec.gov/Archives/edgar/data/{CIK}/{acc.replace('-', '')}/{ex[0]}", le, f"6-K exhibit {T} {fd} (CK-1)", f.SEC_UA, exc)
        txt = text(le)
        if re.search(r"(third|second|first|fourth) quarter .{0,40}results|financial results", txt, re.I) and re.search(r"Total revenues|revenues", txt):
            print("   earnings release:", fd)
            break
    p1 = int(dt.datetime(2019, 1, 1, tzinfo=dt.timezone.utc).timestamp())
    p2 = int(dt.datetime.now(dt.timezone.utc).timestamp())
    if not s1.has_file(f"data/six_q/raw/prices/ck1/{T}.json"):
        f._get("yahoo", f"https://query1.finance.yahoo.com/v8/finance/chart/{T}?period1={p1}&period2={p2}&interval=1d", f"prices/ck1/{T}.json",
               f"price {T} since 2019 (CK-1)", f.YAHOO_UA, exc)


def text(lf):
    return re.sub(r"\s+", " ", textify.render(s1.load_verified(f"data/six_q/raw/{lf}" if not lf.startswith("data/") else lf)))


def gate_20f(sub_, cf_, run_date):
    rows = s1.recent_filings(sub_)
    annual = s1.latest(rows, ("10-K", "20-F", "40-F"))
    if annual is None or annual["form"] != "20-F":
        return False, "CK-1: expected a 20-F", None
    if (run_date - dt.date.fromisoformat(annual["filingDate"])).days > s1.STALE_DAYS:
        return False, "NOT_CHECKED: stale", annual
    for c in s1.CONCEPTS["REV"]:
        if any(x["accn"] == annual["accessionNumber"] for x in s1.unit_facts(cf_, c, "USD")):
            return True, "included (CK-1 20-F gate exception)", annual
    return False, "CK-1: no us-gaap USD revenue fact in the 20-F", annual


def run():
    br = s1.base_rates()
    cpi = s1.bls_deflator(s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_2015.json"), s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_latest.json"))
    pf = f"data/six_q/raw/prices/ck1/{T}.json"
    chart = json.loads(s1.load_verified(pf))
    price = s4.price_for_run(chart, s1.fetched_at(pf), RUN)
    # CK-1 exception, implemented in memory only: CHKP's 20-F filings and facts are presented to the unchanged code as its
    # annual report (form "20-F" -> "10-K", "20-F/A" -> "10-K/A"). Files on disk are untouched; nothing changes for other companies.
    orig_load, orig_tenk = s1.load_verified, uw1.tenk
    targets = (f"CIK{CIK:010d}.json",)

    def load_relabelled(lf):
        raw = orig_load(lf)
        if str(lf).endswith(targets):
            d = json.loads(raw)
            if "filings" in d:
                r = d["filings"]["recent"]
                r["form"] = [{"20-F": "10-K", "20-F/A": "10-K/A"}.get(x, x) for x in r["form"]]
            else:
                for tax in d.get("facts", {}).values():
                    for body in tax.values():
                        for xs in body.get("units", {}).values():
                            for x in xs:
                                x["form"] = {"20-F": "10-K", "20-F/A": "10-K/A"}.get(x.get("form"), x.get("form"))
            return json.dumps(d).encode()
        return raw
    s1.load_verified = load_relabelled
    uw1.tenk = lambda t: (sub(), {"accessionNumber": annual20f()["accessionNumber"]}, annual20f()["primaryDocument"])
    try:
        sq = s4.compute4(T, sub(), cf(), price, cpi["deflator_to_2015"], br, RUN)
        sq["group"] = "Owner addition: cybersecurity software"
        out = {"sq": sq}
        if sq.get("status") == "included":
            r = s4.underwrite4(T, sq, "close", br, RUN)
            r["uw2"] = uw2.stress(r)
            r["uw2_checks"] = uw2_checks.check(T, r["uw2"]["owner_cash_used_usd_m"])
            out["uw"] = r
            out["valuation_history"] = vh(r, chart)
        out["insiders"] = insiders()
    finally:
        s1.load_verified, uw1.tenk = orig_load, orig_tenk
    (HERE / "ck1_output.json").write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    s = out.get("uw", {}).get("scenarios", {})
    print("status", sq.get("status"), "basis", sq.get("basis"), "price", sq.get("price"), "mv_b", sq.get("market_value_usd_b"),
          "oc", sq.get("owner_cash_usd_m"), "Q1", [((sq.get("Q1") or {}).get(b) or {}).get("label") for b in ("strict", "upkeep")],
          "Q2", sq.get("Q2"), "Q4", (sq.get("Q4") or {}).get("label"))
    if s:
        print("scen", {k: v["return_10y"] for k, v in s.items()}, "lopsided", out["uw"]["lopsided_on_price"], "S1", out["uw"]["uw2"]["S1_breakeven_yearly_change"],
              "S2", out["uw"]["uw2"]["S2_bear_return_from_mean3"])
    print("valuation history", out.get("valuation_history", {}).get("today"), out.get("valuation_history", {}).get("past"))
    print("insiders", json.dumps(out["insiders"])[:400])


def vh(r, chart):
    ch = chart["chart"]["result"][0]
    cl = [(dt.datetime.fromtimestamp(a, s1.NY).date().isoformat(), b) for a, b in zip(ch["timestamp"], ch["indicators"]["quote"][0]["close"]) if b is not None]
    g = cf()["facts"]["us-gaap"]
    past = []
    for fy_end, h in sorted(r["history"].items()):
        xs = [x for x in g.get(r["concepts"]["ocf"], {}).get("units", {}).get("USD", []) if x["end"] == fy_end and x.get("form", "").startswith(("10-K", "20-F"))
              and x.get("start") and 350 <= (dt.date.fromisoformat(fy_end) - dt.date.fromisoformat(x["start"])).days <= 380]
        fd = min((x["filed"] for x in xs), default=None)
        ocps = h.get("owner_cash_per_share")
        px = next(((d, p) for d, p in cl if fd and d >= fd), None)
        if fd and px and fd >= cl[0][0]:
            past.append({"fy": fy_end[:4], "filed": fd, "price": round(px[1], 2), "ocps": ocps, "multiple": round(px[1] / ocps, 1) if ocps and ocps > 0 else None})
    oc = r["uw2"]["owner_cash_used_usd_m"]
    today = round(r["market_value_usd_b"] * 1e3 / oc, 1) if oc > 0 else None
    m = [x["multiple"] for x in past if x["multiple"]]
    return {"today": today, "past": past, "past_low": min(m) if m else None, "past_median": statistics.median(m) if m else None, "past_high": max(m) if m else None}


def insiders():
    sys.path.insert(0, str(SQ / "bk1"))
    import csv
    import io
    import zipfile
    import bk1
    trades = []
    for url, q in bk1.links():
        z = zipfile.ZipFile(io.BytesIO(s1.load_verified(f"data/six_q/raw/sec/insider/{q}_form345.zip")))
        subs = {r["ACCESSION_NUMBER"]: bk1.iso(r["FILING_DATE"]) for r in bk1.tsv(z, "SUBMISSION.TSV") if r["ISSUERCIK"].lstrip("0") == str(CIK)}
        owners = {}
        for r in bk1.tsv(z, "REPORTINGOWNER.TSV"):
            if r["ACCESSION_NUMBER"] in subs:
                owners.setdefault(r["ACCESSION_NUMBER"], []).append((r.get("RPTOWNERNAME"), r.get("RPTOWNER_RELATIONSHIP"), r.get("RPTOWNER_TITLE")))
        for r in bk1.tsv(z, "NONDERIV_TRANS.TSV"):
            if r["ACCESSION_NUMBER"] in subs and r.get("TRANS_CODE") in ("P", "S"):
                sh, px = bk1.num(r.get("TRANS_SHARES")), bk1.num(r.get("TRANS_PRICEPERSHARE"))
                trades.append({"code": r["TRANS_CODE"], "date": bk1.iso(r.get("TRANS_DATE")), "shares": sh, "price": px, "value": sh * px if sh and px else None,
                               "owners": owners.get(r["ACCESSION_NUMBER"], [])})
    r = sub()["filings"]["recent"]
    after = sum(1 for i, fm in enumerate(r["form"]) if fm == "4" and r["filingDate"][i] > "2026-09-30")
    P = [x for x in trades if x["code"] == "P"]
    Sx = [x for x in trades if x["code"] == "S"]
    return {"window": "Forms 3/4/5 filed 2025-10-01 to 2026-09-30", "purchases_n": len(P), "purchases_usd": round(sum(x["value"] or 0 for x in P)),
            "sales_n": len(Sx), "sales_usd": round(sum(x["value"] or 0 for x in Sx)), "purchase_detail": P,
            "sellers": sorted({o[0] for x in Sx for o in x["owners"]}), "forms4_after_window": after}


def extract():
    out = {}
    for p in sorted(Path("data/six_q/raw/sec/filings/ck1").glob(f"{T}_6k_*_ex.htm")):
        tx = text(str(p))
        hits = [{"pos": pos, "sentence": s} for pos, s in textsplit.sentences(tx, KW)
                if re.search(r"\d", s) and any(re.search(r"(?<![A-Za-z])" + re.escape(k) + r"(?![A-Za-z])", s) for k in KW)]
        out[p.name] = hits
        print(p.name, len(tx), "hits", len(hits))
    (HERE / "ck1_extract.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    {"fetch": fetch, "run": run, "extract": extract}[sys.argv[1]]()
