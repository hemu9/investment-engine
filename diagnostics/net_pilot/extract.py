"""NET pilot, NET-1 (DR-4 (a)): deterministic extraction of Cloudflare's
reported financials, and derived metrics, from manifest-verified SEC files.

Diagnostic only. No `MetricObservation`, no production module, no store
write. Writes `extract_output.json`; a rerun on the same raw files is
byte-identical.

    python3 -I diagnostics/net_pilot/extract.py

Sources:
  * XBRL company facts (`companyfacts`), us-gaap facts only. Each fact keeps
    its accession, form, fiscal labels, period and the EDGAR acceptance time
    of its filing (from the submissions index).
  * Annual values: FY duration facts (363-371 elapsed days) taken from the
    fiscal year's OWN 10-K (accession of that 10-K), "as first reported in
    the annual report". Every other reported value for the same concept and
    period is compared; any difference is listed as a conflict, never
    resolved.
  * Nine-month values: the 9M duration facts of the latest 10-Q, which
    reports both 2026 and 2025 on the same basis.
  * Instants: balance-sheet facts at each fiscal year end, from that year's
    10-K, and at the latest 10-Q's period end.
  * Text metrics (`TEXT_PATTERNS`): regexes over the deterministic text
    rendering (`textify.render`) of each manifest-verified document. The
    matched text is stored verbatim with its document.

Derived metrics (formula ids are stable; arithmetic is exact rational,
rendered to 4 dp; no float):
  F-GROWTH      R_t / R_{t-1} - 1, both values from the year-t 10-K
  F-GM          GrossProfit / Revenue
  F-OM          OperatingIncomeLoss / Revenue
  F-OCFM        NetCashProvidedByUsedInOperatingActivities / Revenue
  F-CAPEX-PPE   PaymentsToAcquirePropertyPlantAndEquipment / Revenue
  F-FCF-A       OCF - PaymentsToAcquirePropertyPlantAndEquipment
                (capitalized internal-use software is not in company facts;
                see the dossier: the company's own FCF also deducts it)
  F-SBC-CF      ShareBasedCompensation (cash-flow add-back) / Revenue
  F-WASO-D      WeightedAverageNumberOfDilutedSharesOutstanding_t / _{t-1} - 1
No owner-earnings, valuation or net-debt figure is derived (Phase 0 brief AT-4, B-5).
"""

from __future__ import annotations

import datetime as dt
import json
import re
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sec_fetch as sf  # noqa: E402
import textify  # noqa: E402

OUT = sf.HERE / "extract_output.json"
CF = "data/net_pilot/raw/sec/companyfacts/CIK0001477333.json"

FLOW = [
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "CostOfRevenue",
    "GrossProfit",
    "SellingAndMarketingExpense",
    "ResearchAndDevelopmentExpense",
    "GeneralAndAdministrativeExpense",
    "OperatingIncomeLoss",
    "InvestmentIncomeNonoperating",
    "NetIncomeLoss",
    "NetCashProvidedByUsedInOperatingActivities",
    "PaymentsToAcquirePropertyPlantAndEquipment",
    "PaymentsToAcquireBusinessesNetOfCashAcquired",
    "ShareBasedCompensation",
    "AllocatedShareBasedCompensationExpense",
    "PaymentsForRepurchaseOfCommonStock",
    "RestructuringCharges",
    "Depreciation",
    "WeightedAverageNumberOfDilutedSharesOutstanding",
    "WeightedAverageNumberOfSharesOutstandingBasic",
]
INSTANT = [
    "CashAndCashEquivalentsAtCarryingValue",
    "AvailableForSaleSecuritiesDebtSecuritiesCurrent",
    "ConvertibleDebtCurrent",
    "ConvertibleDebtNoncurrent",
    "RevenueRemainingPerformanceObligation",
    "OperatingLeaseLiabilityCurrent",
    "OperatingLeaseLiabilityNoncurrent",
    "Goodwill",
]
TEXT_PATTERNS = {
    "DBNR_QUARTER": r"dollar-based net retention rate of (\d{2,3})% for the three months ended ([A-Z][a-z]+ \d{1,2}, \d{4})",
    "DBNR_RANGE": r"dollar-based net retention rates ranging from (\d{2,3})% to (\d{2,3})% during the (?:four quarters|year)[^.]{0,40}?ended December 31, (\d{4})",
    "PAYING_CUSTOMERS": r"we had approximately ([\d,]+) paying customers",
    "LARGE_CUSTOMERS_10Q": r"paying customers with Annualized Revenue greater than \$100,000 was ([\d,]+) and ([\d,]+) for the three months ended ([A-Z][a-z]+ \d{1,2}, \d{4}) and ([A-Z][a-z]+ \d{1,2}, \d{4})",
    "LARGE_CUSTOMERS_10K": r"[Ll]arge customer count has increased from ([\d,]+) as of December 31, (\d{4}) to ([\d,]+) as of December 31, (\d{4})(?: to ([\d,]+) as of December 31, (\d{4}))?",
    "RPO": r"remaining performance obligations was \$([\d,.]+) (million|billion)\. As of ([A-Z][a-z]+ \d{1,2}, \d{4}), the Company expected to recognize (\d{1,3})% of its remaining performance obligations as revenue over the next 12 months",
    "NETWORK_CITIES": r"our network spans (?:more than |over |approximately )?([\d,]+) cities in (?:more than |over )?([\d,]+) countries",
    "NO_10PCT_CUSTOMER": r"No single customer accounted for more than 10% of our revenue in the years ended December 31, [^.]+",
}


def _days(f: dict) -> int | None:
    if "start" not in f:
        return None
    return (dt.date.fromisoformat(f["end"]) - dt.date.fromisoformat(f["start"])).days


def _r4(x: Fraction | None) -> str | None:
    if x is None:
        return None
    q = x * 10000
    n, r = divmod(q.numerator, q.denominator)
    if 2 * r > q.denominator or (2 * r == q.denominator and n % 2):
        n += 1
    sign = "-" if n < 0 else ""
    n = abs(n)
    return f"{sign}{n // 10000}.{n % 10000:04d}"


def main() -> None:
    subs = {r["accessionNumber"]: r for r in sf.filings()}
    facts = json.loads(sf.load_verified(CF))["facts"]["us-gaap"]
    tenk = {r["reportDate"][:4]: r["accessionNumber"] for r in subs.values() if r["form"] == "10-K"}
    q_latest = max((r for r in subs.values() if r["form"] == "10-Q"), key=lambda r: r["reportDate"])

    def unit_facts(concept: str) -> list[dict]:
        units = facts.get(concept, {}).get("units", {})
        out = []
        for u, fs in units.items():
            for f in fs:
                out.append({**f, "unit": u})
        return out

    def prov(f: dict) -> dict:
        s = subs.get(f["accn"], {})
        return {"accn": f["accn"], "form": f["form"], "filed": f["filed"],
                "acceptanceDateTime": s.get("acceptanceDateTime"), "fy": f.get("fy"), "fp": f.get("fp"),
                "frame": f.get("frame"), "start": f.get("start"), "end": f["end"], "unit": f["unit"], "val": f["val"]}

    conflicts = []
    annual: dict[str, dict[str, dict]] = {}
    for c in FLOW:
        fs = [f for f in unit_facts(c) if (_days(f) or 0) in range(363, 372)]
        by_end: dict[str, list[dict]] = {}
        for f in fs:
            by_end.setdefault(f["end"], []).append(f)
        for end, group in sorted(by_end.items()):
            year = end[:4]
            own = [f for f in group if f["accn"] == tenk.get(year) and f["form"] == "10-K"]
            vals = sorted({(f["val"], f["unit"]) for f in group})
            if len(vals) > 1:
                conflicts.append({"concept": c, "period_end": end, "values": [prov(f) for f in group]})
            if own:
                annual.setdefault(c, {})[year] = prov(own[0])
    nine: dict[str, dict[str, dict]] = {}
    for c in FLOW:
        for f in unit_facts(c):
            if f["accn"] == q_latest["accessionNumber"] and (_days(f) or 0) in range(270, 276):
                nine.setdefault(c, {})[f["end"][:4]] = prov(f)
    instants: dict[str, dict[str, dict]] = {}
    for c in INSTANT:
        for f in unit_facts(c):
            if "start" in f:
                continue
            year = f["end"][:4]
            if f["end"].endswith("-12-31") and f["accn"] == tenk.get(year):
                instants.setdefault(c, {})[f["end"]] = prov(f)
            elif f["accn"] == q_latest["accessionNumber"] and f["end"] == q_latest["reportDate"]:
                instants.setdefault(c, {})[f["end"]] = prov(f)

    rev = "RevenueFromContractWithCustomerExcludingAssessedTax"

    def val(table, c, k):
        e = table.get(c, {}).get(k)
        return Fraction(e["val"]) if e else None

    def ratio(a, b):
        return None if a is None or b in (None, 0) else a / b

    derived = {}
    years = sorted(annual.get(rev, {}))
    for y in years:
        prior = str(int(y) - 1)
        own_accn = tenk[y]
        prior_in_own = next((f for f in unit_facts(rev) if f["accn"] == own_accn and f["end"] == f"{prior}-12-31"
                             and (_days(f) or 0) in range(363, 372)), None)
        r = val(annual, rev, y)
        d = {
            "F-GROWTH": _r4(ratio(r, Fraction(prior_in_own["val"])) - 1) if prior_in_own else None,
            "F-GM": _r4(ratio(val(annual, "GrossProfit", y), r)),
            "F-OM": _r4(ratio(val(annual, "OperatingIncomeLoss", y), r)),
            "F-OCFM": _r4(ratio(val(annual, "NetCashProvidedByUsedInOperatingActivities", y), r)),
            "F-CAPEX-PPE": _r4(ratio(val(annual, "PaymentsToAcquirePropertyPlantAndEquipment", y), r)),
            "F-SBC-CF": _r4(ratio(val(annual, "ShareBasedCompensation", y), r)),
        }
        ocf, ppe = val(annual, "NetCashProvidedByUsedInOperatingActivities", y), val(annual, "PaymentsToAcquirePropertyPlantAndEquipment", y)
        d["F-FCF-A"] = str(ocf - ppe) if ocf is not None and ppe is not None else None
        w, wp = val(annual, "WeightedAverageNumberOfDilutedSharesOutstanding", y), val(annual, "WeightedAverageNumberOfDilutedSharesOutstanding", prior)
        d["F-WASO-D"] = _r4(ratio(w, wp) - 1) if w is not None and wp else None
        derived[y] = d
    for y in sorted(nine.get(rev, {})):
        r = val(nine, rev, y)
        ocf, ppe = val(nine, "NetCashProvidedByUsedInOperatingActivities", y), val(nine, "PaymentsToAcquirePropertyPlantAndEquipment", y)
        derived[f"9M{y}"] = {
            "F-GM": _r4(ratio(val(nine, "GrossProfit", y), r)),
            "F-OM": _r4(ratio(val(nine, "OperatingIncomeLoss", y), r)),
            "F-OCFM": _r4(ratio(ocf, r)),
            "F-CAPEX-PPE": _r4(ratio(ppe, r)),
            "F-SBC-CF": _r4(ratio(val(nine, "ShareBasedCompensation", y), r)),
            "F-FCF-A": str(ocf - ppe) if ocf is not None and ppe is not None else None,
        }
    if "2026" in nine.get(rev, {}) and "2025" in nine.get(rev, {}):
        derived["9M2026"]["F-GROWTH"] = _r4(val(nine, rev, "2026") / val(nine, rev, "2025") - 1)

    text_metrics = []
    for e in json.loads(sf.MANIFEST.read_text()):
        lf = e["local_file"]
        if e["http_status"] != 200 or not lf.endswith(".htm") or lf.endswith("-index.htm"):
            continue
        acc = lf.split("/")[-2]
        rendered = re.sub(r"\s+", " ", textify.render(sf.load_verified(lf)))
        for name, pat in TEXT_PATTERNS.items():
            for m in re.finditer(pat, rendered):
                text_metrics.append({"metric": name, "accn": acc, "document": lf.split("/")[-1],
                                     "form": subs.get(acc, {}).get("form"),
                                     "acceptanceDateTime": subs.get(acc, {}).get("acceptanceDateTime"),
                                     "groups": list(m.groups()), "quote": m.group(0)})

    out = {
        "generated_from": {"companyfacts_sha256": next(e["sha256"] for e in json.loads(sf.MANIFEST.read_text()) if e["local_file"] == CF),
                           "latest_10q": q_latest["accessionNumber"], "annual_10k_accessions": tenk},
        "annual_as_first_reported": annual,
        "nine_months_latest_10q": nine,
        "instants": instants,
        "derived": derived,
        "conflicts_preserved": conflicts,
        "text_metrics": text_metrics,
    }
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(f"annual concepts {len(annual)}; 9M concepts {len(nine)}; instants {len(instants)}; "
          f"conflicts {len(conflicts)}; text matches {len(text_metrics)}")


if __name__ == "__main__":
    main()
