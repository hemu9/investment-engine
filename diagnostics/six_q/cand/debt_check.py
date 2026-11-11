"""POST HOC debt check for the candidates whose SQ-3 debt label is "Unknown" (no new data).

From companyfacts on disk, the latest balance-sheet values (on or after 2025-09-01) of standard debt and cash concepts are read, along
with the latest year-to-date interest expense and operating income from the same filing period. The values are reported as facts;
no label is assigned and SQ-3's Q4 rule is unchanged. Writes debt_check.json.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ / "uw1"), str(HERE)]
import sixq as s1  # noqa: E402
import uw1  # noqa: E402
import cand_page  # noqa: E402

DEBT = ["DebtAndCapitalLeaseObligations", "LongTermDebt", "LongTermDebtNoncurrent", "LongTermDebtCurrent", "DebtCurrent",
        "ShortTermBorrowings", "LongTermDebtAndCapitalLeaseObligations", "ConvertibleNotesPayable"]
CASH = ["CashAndCashEquivalentsAtCarryingValue"]
FLOW = ["InterestExpenseNonoperating", "InterestExpense", "OperatingIncomeLoss"]


def latest(g, c, instant=True):
    fs = [x for x in g.get(c, {}).get("units", {}).get("USD", []) if x["end"] >= "2025-09-01" and (not x.get("start")) == instant]
    if not fs:
        return None
    x = max(fs, key=lambda x: (x["end"], x["filed"], -(0 if instant else len(x.get("start", "")))))
    return {"val_m": round(x["val"] / 1e6, 1), "end": x["end"], "start": x.get("start"), "form": x["form"]}


def main():
    C, _ = cand_page.load()
    out = {}
    for t in sorted(C):
        if C[t]["debt"] != "Unknown":
            continue
        g = json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{uw1.CMAP[t]:010d}.json"))["facts"]["us-gaap"]
        out[t] = {"debt": {c: v for c in DEBT if (v := latest(g, c))}, "cash": {c: v for c in CASH if (v := latest(g, c))},
                  "flows": {c: v for c in FLOW if (v := latest(g, c, instant=False))}}
        print(t, json.dumps(out[t])[:400])
    (HERE / "debt_check.json").write_text(json.dumps({"status": "POST HOC debt facts for SQ-3 'Unknown' debt labels", "companies": out}, indent=1) + "\n")


if __name__ == "__main__":
    main()
