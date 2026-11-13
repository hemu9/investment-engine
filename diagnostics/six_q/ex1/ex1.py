"""EX-1 (EX1_PLAN.md): assemble part U and part E for FIX, SANM, IESC. Writes ex1_output.json; verifies every quote verbatim."""

import glob
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ.parent / "net_pilot")]
import sixq as s1  # noqa: E402
import textify  # noqa: E402

CO = {"FIX": 1035983, "SANM": 897723, "IESC": 1048268}
RUNS = {"FIX": "FIX_2026-11-13.json", "SANM": "SANM_2026-11-13.json", "IESC": "IESC_2026-11-13_split_corrected.json"}
# Vote rows quoted verbatim from each 8-K item 5.07 (rendered text); numbers parsed from the quotes themselves.
VOTES = {
 "FIX": {"pay": "Advisory vote regarding approval of the compensation paid by the Company to its named executive officers: | Votes For Votes For as a Percentage of Votes Cast | Votes Against | Votes Abstain | 28,296,391 | 96.41% | 1,053,045 | 83,323",
         "directors": ["Cindy L. Wallis-Lage | 26,260,153 | 89.22% | 3,172,606", "Herman E. Bulls | 27,416,615 | 93.15% | 2,016,144"]},
 "SANM": {"pay": "To approve, on an advisory (non-binding) basis, the compensation of the Company’s named executive officers. | For | Against | Abstain | Broker Non- Votes | | 39,455,563 | | 9,020,980 | | 27,182",
          "directors": ["Mythili Sankaran | | 27,580,680 | | 20,896,872", "Joseph G. Licata | | 39,495,174 | | 8,990,753", "Susan A. Johnson | | 40,455,204 | | 8,023,528",
                        "David V. Hedley III | | 40,504,828 | | 7,975,501"],
          "other": "“Proposal 5 – Independent Board Chairman,” requesting that the Board of Directors adopt a policy in order that two separate people hold the office of the Chairman and the office of the CEO. | For | Against | Abstain | Broker Non- Votes | | 5,761,319 | | 42,678,217"},
 "IESC": {"pay": "Approval, by advisory vote, of the compensation of the Company’s named executive officers, as described in the proxy statement for the Annual Meeting: | 16,424,769 | | 1,275,174 | | 9,569",
          "directors": ["Joe D. Koshkin | | 17,111,245 | | 598,267", "Todd M. Cleveland | | 17,211,450 | | 498,062"]},
}


def text(lf):
    return re.sub(r"\s+", " ", textify.render(s1.load_verified(lf)))


def nums(q):
    return [int(x.replace(",", "")) for x in re.findall(r"\b\d{1,3}(?:,\d{3})+\b", q)]


def votes(t):
    lf = glob.glob(f"data/six_q/raw/sec/filings/ex1/{t}_507_*.htm")[0]
    tx = text(lf)
    v = VOTES[t]
    out = {"source": lf.split("/")[-1], "missing": []}
    for q in [v["pay"], *v["directors"], v.get("other", "")]:
        if q and q not in tx:
            out["missing"].append(q[:60])
    n = nums(v["pay"])
    fr, ag = n[0], n[1]
    out["say_on_pay_for_share"] = round(fr / (fr + ag), 4)
    out["directors"] = []
    for q in v["directors"]:
        name = q.split(" |")[0]
        a, b = nums(q)[:2]
        out["directors"].append({"name": name, "for_share": round(a / (a + b), 4)})
    if v.get("other"):
        a, b = nums(v["other"])[:2]
        out["independent_chair_proposal_for_share"] = round(a / (a + b), 4)
    out["quotes"] = v
    return out


def holders13(t, cik):
    out = {"13D": [], "13G": []}
    for lf in sorted(glob.glob(f"data/six_q/raw/sec/filings/ex1/{t}_13*")):
        raw = s1.load_verified(lf).decode("utf-8", "replace")
        issuer = re.findall(r"<issuerCik>0*(\d+)</issuerCik>", raw) or re.findall(r"<issuerCIK>0*(\d+)</issuerCIK>", raw)
        if issuer and int(issuer[0]) != cik:
            continue  # filed by the company about another issuer
        kind = "13D" if "_13D_" in lf else "13G"
        names = re.findall(r"<reportingPersonName>(.*?)</reportingPersonName>", raw)
        pct = re.findall(r"<classPercent>(.*?)</classPercent>", raw) or re.findall(r"<percentOfClass>(.*?)</percentOfClass>", raw)
        ev = re.findall(r"<eventDateRequiresFilingThisStatement>(.*?)</eventDateRequiresFilingThisStatement>", raw) or re.findall(r"<dateOfEvent>(.*?)</dateOfEvent>", raw)
        rec = {"file": lf.split("/")[-1], "event": ev[0] if ev else None, "holder": names[0] if names else None, "percent": pct[0] if pct else None}
        if kind == "13D":
            p4 = re.search(r"<transactionPurpose>(.*?)</transactionPurpose>", raw, re.S)
            p5 = re.search(r"<transactionDesc>(.*?)</transactionDesc>", raw, re.S)
            rec["item4_start"] = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", p4.group(1)))[:420] if p4 else None
            rec["item5c"] = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", p5.group(1)))[:420] if p5 else None
        if names or pct:
            out[kind].append(rec)
    return out


def main():
    f13 = json.loads((HERE / "ex1_13f.json").read_text())
    out = {"plan": "EX1_PLAN.md", "influence": "SHADOW_ONLY", "companies": {}}
    bad = []
    for t, cik in CO.items():
        r = json.loads((SQ / "uwb" / "runs" / RUNS[t]).read_text())
        uw, sq = r["uw"], r["sq"]
        c1 = (uw.get("uw2_checks") or {}).get("C1_prepayments")
        oc = sq["owner_cash_usd_m"]["strict"]
        prepay = None
        if isinstance(c1, dict):
            prepay = {"from": c1["from"], "to": c1["to"], "change_usd_m": c1["change_usd_m"], "share_of_owner_cash": c1["change_over_ttm_owner_cash"],
                      "owner_cash_excl_prepayment_build_usd_m": round(oc - c1["change_usd_m"], 1)}
        v = votes(t)
        bad += [f"{t}: {m}" for m in v["missing"]]
        out["companies"][t] = {"run": RUNS[t], "verdict": r["asymmetric"], "price": sq["price"], "price_factor": r.get("price_factor"),
                               "mv_b": sq["market_value_usd_b"], "owner_cash_m": oc, "multiple": r["valuation_history"]["today"],
                               "scenarios": {k: v_["return_10y"] for k, v_ in uw["scenarios"].items()}, "S1": uw["uw2"]["S1_breakeven_yearly_change"],
                               "S2": uw["uw2"]["S2_bear_return_from_mean3"], "ttm_over_mean3": uw["uw2"]["S2_ttm_over_mean3"],
                               "prepayments": prepay, "vm": r.get("vm"), "insiders": r["insiders"], "buybacks": r["buybacks"],
                               "votes": v, "holders13": holders13(t, cik), "f13": f13["companies"][t], "q4": sq["Q4"], "d15": r.get("d15_note")}
    out["verbatim_check"] = {"missing": bad}
    (HERE / "ex1_output.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    print("verbatim missing:", bad)
    for t, c in out["companies"].items():
        print(t, c["verdict"], "mult", c["multiple"], "scen", c["scenarios"], "prepay", c["prepayments"], "pay", c["votes"]["say_on_pay_for_share"],
              "dirs", c["votes"]["directors"], "13D", len(c["holders13"]["13D"]), "13G", [(x["holder"], x["percent"], x["event"]) for x in c["holders13"]["13G"]][:6])


if __name__ == "__main__":
    main()
