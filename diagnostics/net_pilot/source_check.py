"""NET pilot: acceptance checks for NET-1 (Phase 0 brief §6, AT-1 to AT-3, AT-9).

    python3 -I diagnostics/net_pilot/source_check.py

C1  every manifest entry (prices and SEC) matches its local raw file (size, sha256)
C2  every quotation in quotes.json occurs verbatim in the deterministic,
    whitespace-normalized rendering of its hash-verified raw document
C3  every text-metric match in extract_output.json does too
C4  extract.py, price_event.py, valuation_v1.py, valuation_v1_posthoc.py and drivers_v003.py reproduce
    their outputs byte for byte (drivers_v003.py also stops on a failed R-1/R-2 reconciliation)
C5  cross-source reconciliations (XBRL company facts vs the earnings release),
    exact integer arithmetic in USD thousands or USD
C6  internal identities in the XBRL annual table: GP = Revenue - CostOfRevenue;
    OpInc = GP - S&M - R&D - G&A (years without restructuring charges)
C7  every quotation id (Qnn or Qnnn) cited in any dossier-folder document exists in quotes.json
C8  NET-4: inside each RESEARCH_AS_OF block of the retrospective, every quotation id and
    accession number resolves to a document accepted at or before that block's cutoff
Exit status is non-zero if any check fails.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import extract  # noqa: E402
import price_event  # noqa: E402
import sec_fetch as sf  # noqa: E402
import textify  # noqa: E402

FAIL: list[str] = []
COUNTS: dict[str, int] = {}


def ok(check: str, cond: bool, msg: str) -> None:
    COUNTS[check] = COUNTS.get(check, 0) + 1
    if not cond:
        FAIL.append(f"{check}: {msg}")


def norm_render(local_file: str) -> str:
    return re.sub(r"\s+", " ", textify.render(sf.load_verified(local_file)))


def num(s: str) -> int:
    s = s.strip().replace(",", "")
    neg = s.startswith("(") and s.endswith(")")
    return -int(s.strip("()")) if neg else int(s)


def main() -> None:
    for m in (sf.MANIFEST, price_event.MANIFEST):
        for e in json.loads(m.read_text()):
            body = (sf.REPO / e["local_file"]).read_bytes()
            ok("C1", len(body) == e["bytes"] and hashlib.sha256(body).hexdigest() == e["sha256"], e["local_file"])

    cache: dict[str, str] = {}
    quotes = {q["id"]: q for q in json.loads((sf.HERE / "quotes.json").read_text())}
    for q in quotes.values():
        lf = f"data/net_pilot/raw/sec/filings/{q['accn']}/{q['document']}"
        ok("C2", q["quote"] in cache.setdefault(lf, norm_render(lf)), q["id"])
    ex = json.loads(extract.OUT.read_text())
    for t in ex["text_metrics"]:
        lf = f"data/net_pilot/raw/sec/filings/{t['accn']}/{t['document']}"
        ok("C3", t["quote"] in cache.setdefault(lf, norm_render(lf)), f"{t['metric']} {t['accn']}")

    import drivers_v003
    import retro
    import valuation_v1
    import valuation_v1_posthoc
    for out, fn in ((extract.OUT, extract.main), (price_event.EVENT_OUT, price_event.event),
                    (valuation_v1.OUT, valuation_v1.main), (valuation_v1_posthoc.OUT, valuation_v1_posthoc.main),
                    (drivers_v003.OUT, drivers_v003.main), (retro.OUT, retro.main)):
        before = out.read_bytes()
        fn()
        ok("C4", out.read_bytes() == before, out.name)

    nine = ex["nine_months_latest_10q"]
    v = lambda c, y: nine[c][y]["val"]  # noqa: E731
    fcf = [num(x) for x in re.findall(r"[\d,]+", quotes["Q39"]["quote"].split("|", 1)[1])]
    capsw = [num(x) for x in re.findall(r"\(?[\d,]+\)?", quotes["Q29"]["quote"].split("|", 1)[1])]
    for i, y in enumerate(("2026", "2025")):
        derived = (v("NetCashProvidedByUsedInOperatingActivities", y) - v("PaymentsToAcquirePropertyPlantAndEquipment", y)) // 1000 + capsw[i]
        ok("C5", derived == fcf[2 + i], f"9M{y} OCF - PPE - capitalized software = company FCF ({derived} vs {fcf[2 + i]})")
    rev9 = [num(x) for x in re.findall(r"[\d,]+", quotes["Q40"]["quote"].split("$", 1)[1])]
    ok("C5", v("RevenueFromContractWithCustomerExcludingAssessedTax", "2026") // 1000 == rev9[2], "9M2026 revenue XBRL vs release")
    ok("C5", v("RevenueFromContractWithCustomerExcludingAssessedTax", "2025") // 1000 == rev9[3], "9M2025 revenue XBRL vs release")
    inst = ex["instants"]
    liq = inst["CashAndCashEquivalentsAtCarryingValue"]["2026-09-30"]["val"] + inst["AvailableForSaleSecuritiesDebtSecuritiesCurrent"]["2026-09-30"]["val"]
    ok("C5", round(liq / 100000) == 51287, f"cash + AFS at 2026-09-30 = $5,128.7M ({liq})")

    ann = ex["annual_as_first_reported"]
    for y in ann["RevenueFromContractWithCustomerExcludingAssessedTax"]:
        g = lambda c: ann[c][y]["val"]  # noqa: E731
        ok("C6", g("GrossProfit") == g("RevenueFromContractWithCustomerExcludingAssessedTax") - g("CostOfRevenue"), f"GP identity {y}")
        if y not in ann.get("RestructuringCharges", {}):
            opx = g("SellingAndMarketingExpense") + g("ResearchAndDevelopmentExpense") + g("GeneralAndAdministrativeExpense")
            ok("C6", g("OperatingIncomeLoss") == g("GrossProfit") - opx, f"OpInc identity {y} ({g('OperatingIncomeLoss')} vs {g('GrossProfit') - opx})")

    dossier_dir = sf.REPO / "docs" / "research_dossiers" / "cloudflare-net-pilot"
    for dpath in sorted(dossier_dir.glob("*.md")):
        for qid in sorted(set(re.findall(r"\bQ\d{2,3}\b", dpath.read_text()))):
            ok("C7", qid in quotes, f"{dpath.name} cites {qid}")

    accepted = {r["accessionNumber"]: r["acceptanceDateTime"] for r in sf.filings()}
    cutoffs = {"T1": json.loads(price_event.EVENT_OUT.read_text())["cutoff"]["T_utc"],
               "T2": json.loads((sf.HERE / "r1_post_hoc_m2.json").read_text())["T2_utc"]}
    retro_text = (dossier_dir / "net4-retrospective.md").read_text()
    for name, t_utc in cutoffs.items():
        t = retro.utc(t_utc)
        block = re.search(rf"<!-- RESEARCH_AS_OF {name} BEGIN -->(.*?)<!-- RESEARCH_AS_OF {name} END -->", retro_text, re.S)
        ok("C8", block is not None, f"{name} block present")
        body = block.group(1) if block else ""
        for qid in sorted(set(re.findall(r"\bQ\d{2,3}\b", body))):
            ok("C8", qid in quotes and retro.utc(accepted[quotes[qid]["accn"]]) <= t, f"{name} cites {qid}")
        for accn in sorted(set(re.findall(r"\b\d{10}-\d{2}-\d{6}\b", body))):
            ok("C8", accn in accepted and retro.utc(accepted[accn]) <= t, f"{name} cites {accn}")

    for c in sorted(COUNTS):
        print(f"{c}: {COUNTS[c]} checks, {sum(1 for f in FAIL if f.startswith(c))} failed")
    for f in FAIL:
        print("FAIL", f)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
