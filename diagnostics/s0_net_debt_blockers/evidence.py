"""S0 data-blocker investigation, part C: parse the retrieved filing passages and trace each blocker.

Read-only diagnostic. Inputs:
- `baseline_inventory.json` (part A);
- the filing pages and concept responses recorded in `fetch_manifest.json` (part B), each re-verified
  against its SHA-256 before use.

    PYTHONPATH=src:. .venv/bin/python diagnostics/s0_net_debt_blockers/evidence.py

`parse_statement` reads one EDGAR-rendered statement page (R*.htm). It returns:
- the title and scale;
- the column headers;
- every row's label, us-gaap/custom element (from the page's own `defref_` anchor) and cell texts;
- the element definitions printed on the page.

Values are kept as printed, in the page's stated scale, and are never rescaled or reinterpreted here.
"""

from __future__ import annotations

import html
import re

_ROW = re.compile(r"<tr[^>]*>(.*?)</tr>", re.S)
_TH = re.compile(r"<th([^>]*)>(.*?)</th>", re.S)
_TD = re.compile(r"<td([^>]*)>(.*?)</td>", re.S)
_DEFREF = re.compile(r"defref_([A-Za-z0-9-]+_[A-Za-z0-9]+)")
_DEFINITION = re.compile(
    r'class="authRefData"[^>]*id="defref_([A-Za-z0-9-]+_[A-Za-z0-9]+)".*?- Definition</a><div><p>(.*?)</p>', re.S)


def _text(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def parse_statement(raw: bytes) -> dict:
    page = raw.decode("utf-8", "replace")
    table = page[page.find('<table class="report"'):]
    table = table[: table.find("</table>")]
    title, header_rows, rows, label_span = None, [], [], 1
    for row in _ROW.findall(table):
        ths = _TH.findall(row)
        if ths:
            cells = []
            for attrs, body in ths:
                if 'class="tl"' in attrs:
                    # The title cell spans the label column plus any footnote-marker columns (e.g. JPM).
                    title = title or _text(body)
                    label_span = int((re.search(r'colspan="(\d+)"', attrs) or [None, "1"])[1])
                    continue
                span = int((re.search(r'colspan="(\d+)"', attrs) or [None, "1"])[1])
                cells += [_text(body)] * span
            header_rows.append(cells)
            continue
        tds = _TD.findall(row)
        if not tds:
            continue
        element = (_DEFREF.search(tds[0][1]) or [None, None])[1]
        rows.append({"label": _text(tds[0][1]), "element": element,
                     "footnote_refs": [_text(b) for _, b in tds[1:label_span] if _text(b)],
                     "cells": [_text(b) for _, b in tds[label_span:]]})
    columns: list[str] = []
    if header_rows:
        width = len(header_rows[-1])
        groups = [r for r in header_rows[:-1] if len(r) == width]
        columns = [" / ".join([g[i] for g in groups] + [header_rows[-1][i]]) for i in range(width)]
    return {
        "title": title, "columns": columns, "rows": rows,
        "definitions": {k: _text(v) for k, v in _DEFINITION.findall(page)},
    }


# =====================================================================================================
# Part C analysis (below): evidence verification, cause assignment, coverage reach, one counterfactual
# =====================================================================================================

import datetime as dt  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
from collections import Counter, defaultdict  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
MANIFEST = HERE / "fetch_manifest.json"
BASELINE = HERE / "baseline_inventory.json"
OUT = HERE / "filing_evidence.json"

# Each quote is checked against the parsed, hash-verified page; a quote that does not match fails the run.
# ROW: (accession, page, element, label prefix, column substring, exact cell text).
# TEXT: (accession, page, exact substring of the page's rendered text).
# DEFINITION: (accession, page, element, exact substring of the element definition printed on the page).
QUOTES: dict[str, tuple] = {
    # AAPL 10-K FY2025 balance sheet
    "AAPL-BS-CP": ("ROW", "0000320193-25-000079", "R5.htm", "us-gaap_CommercialPaper", "Commercial paper", "Sep. 27, 2025", "7,979"),
    "AAPL-BS-LTDC": ("ROW", "0000320193-25-000079", "R5.htm", "us-gaap_LongTermDebtCurrent", "Term debt", "Sep. 27, 2025", "12,350"),
    "AAPL-BS-LTDN": ("ROW", "0000320193-25-000079", "R5.htm", "us-gaap_LongTermDebtNoncurrent", "Term debt", "Sep. 27, 2025", "78,328"),
    # AMGN 10-K FY2025 balance sheet
    "AMGN-BS-LTDC": ("ROW", "0000318154-26-000010", "R5.htm", "us-gaap_LongTermDebtCurrent", "Current portion of long-term debt", "Dec. 31, 2025", "4,599"),
    "AMGN-BS-LTDN": ("ROW", "0000318154-26-000010", "R5.htm", "us-gaap_LongTermDebtNoncurrent", "Long-term debt", "Dec. 31, 2025", "50,005"),
    # DOW 10-K FY2025 balance sheet
    "DOW-BS-NP": ("ROW", "0001751788-26-000018", "R5.htm", "us-gaap_ShortTermBankLoansAndNotesPayable", "Notes payable", "Dec. 31, 2025", "90"),
    "DOW-BS-LTDC": ("ROW", "0001751788-26-000018", "R5.htm", "us-gaap_LongTermDebtAndCapitalLeaseObligationsCurrent", "Long-term debt due within one year", "Dec. 31, 2025", "222"),
    "DOW-BS-LTD": ("ROW", "0001751788-26-000018", "R5.htm", "us-gaap_LongTermDebtAndCapitalLeaseObligations", "Long-Term Debt", "Dec. 31, 2025", "17,849"),
    # DOW 10-K FY2022 income statement
    "DOW-IS-NS": ("ROW", "0001751788-23-000014", "R3.htm", "us-gaap_RevenueFromContractWithCustomerIncludingAssessedTax", "Net sales", "Dec. 31, 2022", "$ 56,902"),
    # HD 10-K FY2025 and Q1 FY2026 10-Q balance sheets; debt maturities total
    "HD-BS-CP": ("ROW", "0001628280-26-019436", "R3.htm", "us-gaap_CommercialPaper", "Short-term debt", "Feb. 01, 2026", "4,464"),
    "HD-BS-LTDC": ("ROW", "0001628280-26-019436", "R3.htm", "us-gaap_LongTermDebtAndCapitalLeaseObligationsCurrent", "Current installments of long-term debt", "Feb. 01, 2026", "4,967"),
    "HD-BS-LTD": ("ROW", "0001628280-26-019436", "R3.htm", "us-gaap_LongTermDebtAndCapitalLeaseObligations", "Long-term debt, excluding current installments", "Feb. 01, 2026", "46,341"),
    "HD-FN-LTD": ("ROW", "0001628280-26-019436", "R63.htm", "us-gaap_LongTermDebt", "Total", "Feb. 01, 2026", "$ 49,397"),
    "HD-Q-CP": ("ROW", "0001628280-26-038247", "R2.htm", "us-gaap_CommercialPaper", "Short-term debt", "Feb. 01, 2026", "4,464"),
    # HON 10-K FY2023, FY2024, FY2025 balance sheets and debt schedules
    "HON23-BS-STB": ("ROW", "0000773840-24-000014", "R5.htm", "us-gaap_ShortTermBorrowings", "Commercial paper and other short-term borrowings", "Dec. 31, 2023", "2,085"),
    "HON23-BS-LTDC": ("ROW", "0000773840-24-000014", "R5.htm", "us-gaap_LongTermDebtAndCapitalLeaseObligationsCurrent", "Current maturities of long-term debt", "Dec. 31, 2023", "1,796"),
    "HON23-BS-LTD": ("ROW", "0000773840-24-000014", "R5.htm", "us-gaap_LongTermDebtAndCapitalLeaseObligations", "Long-term debt", "Dec. 31, 2023", "16,562"),
    "HON24-BS-STB": ("ROW", "0000773840-25-000010", "R5.htm", "us-gaap_ShortTermBorrowings", "Commercial paper and other short-term borrowings", "Dec. 31, 2024", "4,273"),
    "HON24-BS-LTDC": ("ROW", "0000773840-25-000010", "R5.htm", "us-gaap_LongTermDebtAndCapitalLeaseObligationsCurrent", "Current maturities of long-term debt", "Dec. 31, 2024", "1,347"),
    "HON24-BS-LTD": ("ROW", "0000773840-25-000010", "R5.htm", "us-gaap_LongTermDebtAndCapitalLeaseObligations", "Long-term debt", "Dec. 31, 2024", "25,479"),
    "HON24-FN-COMB": ("ROW", "0000773840-25-000010", "R89.htm", "us-gaap_DebtLongtermAndShorttermCombinedAmount", "Total Long-term debt and current related maturities", "Dec. 31, 2024", "26,826"),
    "HON25-BS-STB": ("ROW", "0000773840-26-000013", "R5.htm", "us-gaap_ShortTermBorrowings", "Commercial paper and other short-term borrowings", "Dec. 31, 2025", "5,893"),
    "HON25-BS-LTDC": ("ROW", "0000773840-26-000013", "R5.htm", "us-gaap_LongTermDebtAndCapitalLeaseObligationsCurrent", "Current maturities of long-term debt", "Dec. 31, 2025", "1,546"),
    "HON25-BS-LTD": ("ROW", "0000773840-26-000013", "R5.htm", "us-gaap_LongTermDebtAndCapitalLeaseObligations", "Long-term debt", "Dec. 31, 2025", "27,141"),
    "HON25-FN-COMB": ("ROW", "0000773840-26-000013", "R93.htm", "us-gaap_DebtLongtermAndShorttermCombinedAmount", "Total Long-term debt and current related maturities", "Dec. 31, 2025", "28,687"),
    # JNJ 10-K FY2025 balance sheet and borrowings note
    "JNJ-BS-STB": ("ROW", "0000200406-26-000016", "R3.htm", "us-gaap_ShortTermBorrowings", "Loans and notes payable", "Dec. 28, 2025", "8,495"),
    "JNJ-BS-LTDN": ("ROW", "0000200406-26-000016", "R3.htm", "us-gaap_LongTermDebtNoncurrent", "Long-term debt", "Dec. 28, 2025", "39,438"),
    "JNJ-FN-LTD": ("ROW", "0000200406-26-000016", "R74.htm", "us-gaap_LongTermDebt", "Long-term debt", "Dec. 28, 2025", "$ 41,438"),
    "JNJ-FN-LTDC": ("ROW", "0000200406-26-000016", "R74.htm", "us-gaap_LongTermDebtCurrent", "Less current portion", "Dec. 28, 2025", "2,000"),
    "JNJ-FN-LTDN": ("ROW", "0000200406-26-000016", "R74.htm", "us-gaap_LongTermDebtNoncurrent", "Total long-term debt", "Dec. 28, 2025", "39,438"),
    "JNJ-FN-DC": ("ROW", "0000200406-26-000016", "R75.htm", "us-gaap_DebtCurrent", "Short-term borrowings and the current portion of long-term debt", "Dec. 28, 2025", "$ 8,500"),
    "JNJ-FN-STB": ("ROW", "0000200406-26-000016", "R75.htm", "us-gaap_ShortTermBorrowings", "Loans and notes payable", "Dec. 28, 2025", "8,495"),
    # JPM 10-K FY2025 balance sheet
    "JPM-BS-CASH": ("ROW", "0001628280-26-008131", "R5.htm", "us-gaap_CashAndDueFromBanks", "Cash and due from banks", "Dec. 31, 2025", "$ 21,742"),
    "JPM-BS-DEPB": ("ROW", "0001628280-26-008131", "R5.htm", "us-gaap_InterestBearingDepositsInBanks", "Deposits with banks", "Dec. 31, 2025", "321,596"),
    "JPM-BS-DEP": ("ROW", "0001628280-26-008131", "R5.htm", "us-gaap_Deposits", "Deposits", "Dec. 31, 2025", "2,559,320"),
    "JPM-BS-STB": ("ROW", "0001628280-26-008131", "R5.htm", "us-gaap_ShortTermBorrowings", "Short-term borrowings", "Dec. 31, 2025", "64,776"),
    "JPM-BS-LTD": ("ROW", "0001628280-26-008131", "R5.htm", "us-gaap_LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities", "Long-term debt", "Dec. 31, 2025", "435,206"),
    # MCD 10-K FY2025 balance sheet and debt obligations
    "MCD-BS-LTDN": ("ROW", "0000063908-26-000035", "R7.htm", "us-gaap_LongTermDebtNoncurrent", "Long-term debt", "Dec. 31, 2025", "39,973.0"),
    "MCD-FN-TOTAL": ("ROW", "0000063908-26-000035", "R72.htm", "us-gaap_LongTermDebt", "Total debt obligations", "Dec. 31, 2025", "39,973"),
    "MCD-FN-CP": ("ROW", "0000063908-26-000035", "R72.htm", "us-gaap_CommercialPaper", "Commercial Paper", "Dec. 31, 2025", "798"),
    "MCD-FN-LTDC": ("ROW", "0000063908-26-000035", "R72.htm", "us-gaap_LongTermDebtCurrent", "Current maturities of long term debt", "Dec. 31, 2025", "725"),
    "MCD-FN-RECLASS": ("ROW", "0000063908-26-000035", "R73.htm", "mcd_ShortTermObligationsReclassificationToLongTermObligations", "Reclassification of short-term obligations to long-term obligations", "Dec. 31, 2025", "$ 1,500"),
    # MRK 10-K FY2025 balance sheet and financial-instruments narrative
    "MRK-BS-DC": ("ROW", "0000310158-26-000063", "R5.htm", "us-gaap_DebtCurrent", "Loans payable and current portion of long-term debt", "Dec. 31, 2025", "2,589"),
    "MRK-BS-LTDN": ("ROW", "0000310158-26-000063", "R5.htm", "us-gaap_LongTermDebtNoncurrent", "Long-Term Debt", "Dec. 31, 2025", "46,750"),
    "MRK-BS-DC24": ("ROW", "0000310158-26-000063", "R5.htm", "us-gaap_DebtCurrent", "Loans payable and current portion of long-term debt", "Dec. 31, 2024", "2,649"),
    "MRK-BS-LTDN24": ("ROW", "0000310158-26-000063", "R5.htm", "us-gaap_LongTermDebtNoncurrent", "Long-Term Debt", "Dec. 31, 2024", "34,462"),
    "MRK-FN-COMB": ("ROW", "0000310158-26-000063", "R66.htm", "us-gaap_DebtLongtermAndShorttermCombinedAmount", "Debt, carrying amount", "Dec. 31, 2025", "49,300"),
    "MRK-FN-COMB24": ("ROW", "0000310158-26-000063", "R66.htm", "us-gaap_DebtLongtermAndShorttermCombinedAmount", "Debt, carrying amount", "Dec. 31, 2024", "37,100"),
    # SMG 10-K FY2025 balance sheet and debt components
    "SMG-BS-LTDC": ("ROW", "0000825542-25-000022", "R6.htm", "us-gaap_LongTermDebtCurrent", "Current portion of debt", "Sep. 30, 2025", "57.2"),
    "SMG-BS-LTDN": ("ROW", "0000825542-25-000022", "R6.htm", "us-gaap_LongTermDebtNoncurrent", "Long-term debt", "Sep. 30, 2025", "2,049.2"),
    "SMG-FN-TOTAL": ("ROW", "0000825542-25-000022", "R72.htm", "us-gaap_DebtInstrumentCarryingAmount", "Total debt", "Sep. 30, 2025", "$ 2,119.7"),
    "SMG-FN-FL": ("ROW", "0000825542-25-000022", "R72.htm", "us-gaap_FinanceLeaseLiability", "Finance lease obligations", "Sep. 30, 2025", "14.5"),
    "SMG-FN-COSTS": ("ROW", "0000825542-25-000022", "R72.htm", "us-gaap_UnamortizedDebtIssuanceExpense", "Less unamortized debt issuance costs", "Sep. 30, 2025", "$ 13.3"),
    "SMG-FN-LTD": ("ROW", "0000825542-25-000022", "R73.htm", "us-gaap_LongTermDebt", "Total debt", "Sep. 30, 2025", "$ 2,105.2"),
    # TRV 10-K FY2025 balance sheet
    "TRV-BS-DEBT": ("ROW", "0000086312-26-000065", "R5.htm", "us-gaap_DebtLongtermAndShorttermCombinedAmount", "Debt", "Dec. 31, 2025", "9,267"),
    "TRV-BS-CASH": ("ROW", "0000086312-26-000065", "R5.htm", "us-gaap_Cash", "Cash (including restricted cash of $132 and $131)", "Dec. 31, 2025", "842"),
    # UNH 10-K FY2025, 10-K FY2021, 10-Q Q1 2022
    "UNH25-BS-DC": ("ROW", "0000731766-26-000062", "R3.htm", "us-gaap_DebtCurrent", "Short-term borrowings and current maturities of long-term debt", "Dec. 31, 2025", "6,069"),
    "UNH25-BS-LTDN": ("ROW", "0000731766-26-000062", "R3.htm", "us-gaap_LongTermDebtNoncurrent", "Long-term debt, less current maturities", "Dec. 31, 2025", "72,320"),
    "UNH25-FN-TOTAL": ("TEXT", "0000731766-26-000062", "R17.htm", "Total short-term borrowings and long-term debt $ 77,681 $ 76,180"),
    "UNH25-FN-OTHER": ("TEXT", "0000731766-26-000062", "R17.htm",
                       "long-term debt obligations also included $708 million and $724 million of other financing obligations"),
    "UNH21-BS-LTDC": ("ROW", "0000731766-22-000008", "R3.htm", "us-gaap_LongTermDebtCurrent", "Short-term borrowings and current maturities of long-term debt", "Dec. 31, 2021", "3,620"),
    "UNH21-BS-LTDN": ("ROW", "0000731766-22-000008", "R3.htm", "us-gaap_LongTermDebtNoncurrent", "Long-term debt, less current maturities", "Dec. 31, 2021", "42,383"),
    "UNH21-FN-TOTAL": ("TEXT", "0000731766-22-000008", "R17.htm", "Total short-term borrowings and long-term debt $ 44,632 $ 42,280"),
    "UNH21-FN-OTHER": ("TEXT", "0000731766-22-000008", "R17.htm",
                       "long-term debt obligations also included $1.4 billion and $1.2 billion of other financing obligations"),
    "UNH22Q-BS-DC": ("ROW", "0000731766-22-000019", "R2.htm", "us-gaap_DebtCurrent", "Short-term borrowings and current maturities of long-term debt", "Dec. 31, 2021", "3,620"),
    "UNH22Q-BS-LTDN": ("ROW", "0000731766-22-000019", "R2.htm", "us-gaap_LongTermDebtNoncurrent", "Long-term debt, less current maturities", "Dec. 31, 2021", "42,383"),
    # WMT 10-K FY2026 income statement
    "WMT-IS-NS": ("ROW", "0000104169-26-000055", "R3.htm", "us-gaap_RevenueFromContractWithCustomerExcludingAssessedTax", "Net sales", "Jan. 31, 2026", "$ 706,413"),
    "WMT-IS-OI": ("ROW", "0000104169-26-000055", "R3.htm", "us-gaap_OtherIncome", "Membership and other income", "Jan. 31, 2026", "6,750"),
    "WMT-IS-TR": ("ROW", "0000104169-26-000055", "R3.htm", "us-gaap_Revenues", "Total revenues", "Jan. 31, 2026", "713,163"),
    # Element definitions as printed in the filings (each filing's own taxonomy version)
    "DEF-COMB": ("DEFINITION", "0000086312-26-000065", "R5.htm", "us-gaap_DebtLongtermAndShorttermCombinedAmount",
                 "Represents the aggregate of total long-term debt, including current maturities and short-term debt."),
    "DEF-LTD": ("DEFINITION", "0000063908-26-000035", "R72.htm", "us-gaap_LongTermDebt", "Excludes lease obligation."),
    "DEF-DC": ("DEFINITION", "0000086312-26-000065", "R89.htm", "us-gaap_DebtCurrent", "Amount of debt and lease obligation, classified as current."),
    "DEF-LTDACLO": ("DEFINITION", "0000773840-24-000014", "R78.htm", "us-gaap_LongTermDebtAndCapitalLeaseObligations",
                    "Amount of long-term debt and lease obligation, classified as noncurrent."),
    "DEF-CASH": ("DEFINITION", "0000086312-26-000065", "R5.htm", "us-gaap_Cash", "Amount of currency on hand as well as demand deposits"),
}


def _verified_files() -> tuple[dict, dict]:
    manifest = json.loads(MANIFEST.read_text())
    pages, concepts = {}, {}
    for stage in manifest["stages"].values():
        for e in stage["entries"]:
            if not e["local_path"]:
                continue
            raw = (REPO / e["local_path"]).read_bytes()
            if hashlib.sha256(raw).hexdigest() != e["sha256"]:
                raise SystemExit(f"retrieved file does not match its manifest: {e['local_path']}")
            if e["kind"] == "companyconcept":
                concepts[(e["ticker"], e["concept"])] = raw
            else:
                pages[(e["accession"], Path(e["local_path"]).name)] = raw
    return pages, concepts


def check_quote(spec: tuple, pages: dict) -> dict:
    kind, accn, page = spec[0], spec[1], spec[2]
    raw = pages.get((accn, page))
    if raw is None:
        return {"verified": False, "reason": "page not retrieved"}
    if kind == "TEXT":
        text = _text(raw.decode("utf-8", "replace").split("authRefData")[0])
        return {"verified": spec[3].replace("’", "'") in text.replace("’", "'"), "text": spec[3]}
    parsed = parse_statement(raw)
    if kind == "DEFINITION":
        definition = parsed["definitions"].get(spec[3], "")
        return {"verified": spec[4] in definition, "element": spec[3], "definition": definition}
    _, _, _, element, label, column, cell = spec
    for row in parsed["rows"]:
        if row["element"] == element and row["label"].startswith(label):
            for i, col in enumerate(parsed["columns"]):
                if column in col and i < len(row["cells"]) and row["cells"][i] == cell:
                    return {"verified": True, "element": element, "label": row["label"], "column": col, "cell": cell,
                            "statement": parsed["title"]}
    return {"verified": False, "reason": "no matching row/column/cell", "element": element}


def liabilities_section(raw: bytes) -> list[dict]:
    """Every row of a balance sheet from its first liabilities row through total liabilities (or, failing a total
    liabilities row, the liabilities-and-equity total), so a reader can check which debt lines the face presents."""
    rows = parse_statement(raw)["rows"]
    start = next((i for i, r in enumerate(rows) if r["element"] and "Liabilit" in r["element"]), None)
    if start is None:
        return []
    end = next((i for i in range(start, len(rows)) if rows[i]["element"] in ("us-gaap_Liabilities", "us-gaap_LiabilitiesAndStockholdersEquity")), len(rows) - 1)
    return [{"element": r["element"], "label": r["label"], "cells": r["cells"]} for r in rows[start:end + 1]]


# ---- cause assignment (each row's independently established net-debt condition; evidence-based) ----------

FINDINGS: dict[str, dict] = {
    "ND1": {
        "title": "Combined-total tag (production R1) measures a narrower scope than the balance-sheet debt lines, or a rounded figure",
        "evidence": ["HON25-FN-COMB", "HON25-BS-STB", "HON25-BS-LTDC", "HON25-BS-LTD", "HON24-FN-COMB", "HON24-BS-STB",
                     "UNH25-FN-TOTAL", "UNH25-FN-OTHER", "UNH25-BS-DC", "UNH25-BS-LTDN", "UNH21-FN-TOTAL", "UNH21-FN-OTHER",
                     "UNH21-BS-LTDC", "UNH21-BS-LTDN", "UNH22Q-BS-DC", "UNH22Q-BS-LTDN", "MRK-FN-COMB", "MRK-FN-COMB24",
                     "MRK-BS-DC", "MRK-BS-LTDN", "MRK-BS-DC24", "MRK-BS-LTDN24", "DEF-COMB"],
        "evidence_status": "FILING_QUOTED (HON label; UNH note text). MRK: figures quoted; rounding is a HYPOTHESIS supported by both years",
        "class": "PRODUCTION_MAPPING_LIMITATION (approved S0b-5 rule R1 assumes the element's taxonomy scope)",
        "change": "NORMALIZATION_RULE_CHANGE -> RFC (docs/METHOD_CHANGE_RFC_NET_DEBT_COMBINED_TOTAL_SCOPE.md)",
    },
    "ND2": {
        "title": "Balance-sheet debt lines tagged with concepts production does not capture",
        "evidence": ["AAPL-BS-CP", "AAPL-BS-LTDC", "AAPL-BS-LTDN", "HD-BS-CP", "HD-BS-LTDC", "HD-BS-LTD", "HD-FN-LTD", "HD-Q-CP",
                     "DOW-BS-NP", "DOW-BS-LTDC", "DOW-BS-LTD", "HON23-BS-STB", "HON23-BS-LTDC", "HON23-BS-LTD",
                     "JPM-BS-STB", "JPM-BS-LTD", "DEF-LTD", "DEF-LTDACLO", "DEF-DC"],
        "evidence_status": "FILING_QUOTED at the latest anchor (HON: FY2023); other anchors share the captured pattern",
        "class": "LIMITED_SOURCE_COVERAGE + PRODUCTION_MAPPING_LIMITATION (commercial paper; lease-inclusive debt concepts)",
        "change": "DEBT-DEFINITION DECISION (commercial paper, finance leases) + concept mapping -> owner decision / RFC",
    },
    "ND3": {
        "title": "No separate short-term borrowing line: debt presented as current maturities + noncurrent (AMGN, SMG) "
                 "or as one long-term line including reclassified short-term obligations (MCD)",
        "evidence": ["AMGN-BS-LTDC", "AMGN-BS-LTDN", "SMG-BS-LTDC", "SMG-BS-LTDN", "SMG-FN-TOTAL", "SMG-FN-FL", "SMG-FN-COSTS",
                     "SMG-FN-LTD", "MCD-BS-LTDN", "MCD-FN-TOTAL", "MCD-FN-CP", "MCD-FN-LTDC", "MCD-FN-RECLASS"],
        "evidence_status": "FILING_QUOTED at the latest anchor (face liabilities section recorded in full); other anchors share the captured pattern",
        "class": "PRODUCTION_MAPPING_LIMITATION (no representation without a short-term member; a missing member is never zero)",
        "change": "NEW REPRESENTATION RULE needing evidence that the face has no other debt line -> RFC; companyconcept "
                  "data cannot show absence of a line (presentation source needed)",
    },
    "ND4": {
        "title": "JNJ: short-term line already contains current maturities (R3 counts 2,000 twice); DebtCurrent is a "
                 "narrative figure 5M from the face (R2)",
        "evidence": ["JNJ-BS-STB", "JNJ-BS-LTDN", "JNJ-FN-LTD", "JNJ-FN-LTDC", "JNJ-FN-LTDN", "JNJ-FN-DC", "JNJ-FN-STB"],
        "evidence_status": "FILING_QUOTED figures and labels; that 'Loans and notes payable' contains the 2,000 current "
                           "portion is INFERRED from the quoted labels and sums (no explicit sentence retrieved)",
        "class": "TAG OVERLAP + PRECISION (production's refusal is correct fail-closed behaviour)",
        "change": "NONE required for correctness; resolving needs a precision-aware source (decimals) and an overlap rule -> RFC",
    },
    "ND5": {
        "title": "Cash presented under a concept outside production's cash priority; financial institutions",
        "evidence": ["TRV-BS-CASH", "TRV-BS-DEBT", "JPM-BS-CASH", "JPM-BS-DEPB", "JPM-BS-DEP", "DEF-CASH"],
        "evidence_status": "FILING_QUOTED",
        "class": "PRODUCTION_MAPPING_LIMITATION (restricted-inclusive cash deliberately excluded) + MODEL APPLICABILITY (bank, insurer)",
        "change": "OWNER SCOPE DECISION (whether net debt / the enterprise-basis reverse DCF applies to banks and insurers; K10) "
                  "before any cash mapping",
    },
    "RV1": {
        "title": "WMT: 'Net sales' and 'Total revenues' are distinct face lines (Total = Net sales + Membership and other income)",
        "evidence": ["WMT-IS-NS", "WMT-IS-OI", "WMT-IS-TR"],
        "evidence_status": "FILING_QUOTED",
        "class": "DEFINITION (the REVENUE family maps two different line items to one metric)",
        "change": "OWNER DECISION on the revenue definition (D13 revenue concept families); not an equivalence and no preferred claim chosen",
    },
    "RV2": {
        "title": "DOW: FY2022 10-K tagged Net sales as RevenueFromContractWithCustomerIncludingAssessedTax (not captured); "
                 "FY2022 revenue enters captured data only via the FY2023 10-K comparative (filed 2024-01-31)",
        "evidence": ["DOW-IS-NS"],
        "evidence_status": "FILING_QUOTED",
        "class": "LIMITED_SOURCE_COVERAGE (concept outside the approved revenue family)",
        "change": "OWNER DECISION (tax-inclusive revenue concept) -> RFC; not a timing defect",
    },
}

ND_ISSUER_FINDING = {"AAPL": "ND2", "HD": "ND2", "DOW": "ND2", "HON": "ND2", "JPM": "ND2+ND5", "AMGN": "ND3", "SMG": "ND3",
                     "MCD": "ND3", "JNJ": "ND4", "MRK": "ND1", "UNH": "ND1", "TRV": "ND5"}


def _r1_standalone(formula: str) -> bool:
    return "[R1_COMBINED_TOTAL]" in formula and "agrees with" not in formula


def assign(ticker: str, row: dict, derived: dict) -> dict:
    """Net-debt and revenue cause for one issuer-date, from its independent conditions (never the displayed reason)."""
    out = {}
    nd = row["conditions"]["net_debt"]
    if nd["condition"] == "RESOLVED":
        used = [derived[(a, row["anchor"])] for a, o in row["anchor_evidence"]["production_outcome_by_accession"].items()
                if o["outcome"] == "NET_DEBT_DERIVED"]
        if any(_r1_standalone(f) for f in used):
            out["net_debt"] = "ND1:RESOLVED_FROM_STANDALONE_COMBINED_TOTAL"
    else:
        out["net_debt"] = f"{ND_ISSUER_FINDING[ticker]}:{nd['condition']}"
    rev = row["conditions"]["revenue"]["reason"]
    if rev == "VALUE_CONFLICT":
        out["revenue"] = "RV1:VALUE_CONFLICT"
    elif rev == "INCOHERENT_SNAPSHOT":
        out["revenue"] = "RV2:INCOHERENT_SNAPSHOT" if ticker == "DOW" else "OTHER:INCOHERENT_SNAPSHOT"
    elif rev == "UNSUITABLE_BASIS":
        out["revenue"] = "POLICY:53_WEEK_BASE_REFUSED"
    return out


# ---- coverage reach of the uncaptured face-line concepts (a measurement on today's retrieval, not a rule) ----

FACE_LINE_CONCEPTS = {
    "AAPL": ("us-gaap:CommercialPaper",),
    "HD": ("us-gaap:CommercialPaper", "us-gaap:LongTermDebtAndCapitalLeaseObligationsCurrent",
           "us-gaap:LongTermDebtAndCapitalLeaseObligations"),
    "DOW": ("us-gaap:ShortTermBankLoansAndNotesPayable", "us-gaap:LongTermDebtAndCapitalLeaseObligationsCurrent",
            "us-gaap:LongTermDebtAndCapitalLeaseObligations"),
    "HON": ("us-gaap:LongTermDebtAndCapitalLeaseObligationsCurrent", "us-gaap:LongTermDebtAndCapitalLeaseObligations"),
    "JPM": ("us-gaap:LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities", "us-gaap:CashAndDueFromBanks"),
    "TRV": ("us-gaap:Cash",),
}


def coverage_reach(baseline: dict, concepts: dict) -> dict:
    sys.path.insert(0, str(HERE))
    sys.path.insert(0, str(REPO / "diagnostics" / "s0b3_restatement_incidence"))
    import baseline as part_a  # noqa: E402
    import measure as s0b3  # noqa: E402
    filings = part_a._submissions()
    out = {}
    for ticker, wanted in FACE_LINE_CONCEPTS.items():
        facts = {}
        for concept in wanted:
            data = json.loads(concepts[(ticker, concept)])
            facts[concept] = [f for unit, fs in data["units"].items() for f in fs if f.get("start") is None]
        per_row = []
        for row in baseline["issuers"][ticker]["rows"]:
            as_of = dt.datetime.fromisoformat(row["as_of"] + "T00:00:00+00:00")
            present = {}
            for concept, fs in facts.items():
                visible = []
                for f in fs:
                    dates = [d for d in (filings[ticker].get(f["accn"], (None, None, None))[1], f.get("filed")) if d]
                    bound = s0b3.availability_bound(max(dates)) if dates else None
                    if f["end"] == row["anchor"] and bound is not None and bound <= as_of:
                        visible.append(f["accn"])
                present[concept] = sorted(set(visible))
            per_row.append({"as_of": row["as_of"], "anchor": row["anchor"],
                            "all_face_line_concepts_visible_at_anchor": all(present.values()),
                            "visible_accessions": present})
        out[ticker] = {"rows_with_all_face_line_concepts_at_anchor": sum(r["all_face_line_concepts_visible_at_anchor"] for r in per_row),
                       "rows": per_row}
    return out


# ---- UNIMPLEMENTED counterfactual: candidate rule P-D of the RFC, simulated in this diagnostic only ----------

def _ingest(ticker: str, cik: int, responses: dict, accepted: dict):
    from investment_engine.point_in_time import market_data
    from investment_engine.point_in_time.documents import InMemorySourceChunkRepository, InMemorySourceDocumentRepository
    from investment_engine.point_in_time.metrics import InMemoryMetricObservationRepository
    from investment_engine.point_in_time.period_identity import InMemoryReportedPeriodIdentityRepository
    sys.path.insert(0, str(REPO / "diagnostics" / "s0b3_restatement_incidence"))
    sys.path.insert(0, str(REPO / "diagnostics" / "annual_period_52_53_week"))
    import measure as s0b3  # noqa: E402
    import stage1_comparison as s1  # noqa: E402
    docs = InMemorySourceDocumentRepository()
    chunks = InMemorySourceChunkRepository(docs)
    metrics = InMemoryMetricObservationRepository(docs, chunks)
    identities = InMemoryReportedPeriodIdentityRepository(documents=docs, chunks=chunks, metric_observations=metrics)
    result = market_data.metric_observations_from_xbrl_facts(
        company_id=ticker, cik=cik, concept_responses={p: responses[ticker].get(p) for p in s0b3.CONCEPTS},
        filing_accepted_at=accepted[ticker], documents=docs, metric_observations=metrics, run_id="S0-ND-INVESTIGATION",
        methodology_version="methodology_v2.4", ingested_at=s1.RECORDED, recorded_at=s1.RECORDED,
        chunks=chunks, period_identities=identities,
    )
    return docs, chunks, metrics, identities, result


def counterfactual_p_d() -> dict:
    """P-D (proposed in the RFC, NOT implemented): a combined-total tag is a standalone complete representation
    only when the same accession reports no other captured debt component for that balance-sheet date. Every
    other production rule is unchanged, including that R1 still blocks when it disagrees with a complete
    component representation. Simulated by hiding, from the engine's RESEARCH_AS_OF reads, exactly the NET_DEBT
    observations P-D would not derive. A control run with nothing hidden must reproduce the baseline exactly."""
    from investment_engine.expectations import (
        InMemoryExpectationsGapRepository, ReverseDCFAssumptions, ReverseDCFEngine, TargetVariable,
    )
    from investment_engine.point_in_time import market_data
    from investment_engine.point_in_time.data_health import InMemoryDataHealthRunRepository
    from investment_engine.repricing.prices import InMemoryPriceObservationRepository
    sys.path.insert(0, str(REPO / "diagnostics" / "s0b3_restatement_incidence"))
    sys.path.insert(0, str(REPO / "diagnostics" / "annual_period_52_53_week"))
    import measure as s0b3  # noqa: E402
    import stage1_comparison as s1  # noqa: E402
    import stage2_comparison as s2  # noqa: E402
    _m, responses, accepted = s1._load_inputs(market_data.decode_sec_json)
    debt_concepts = {p for p, m in market_data.DEBT_COMPONENT_METRIC_IDS.items() if not m.startswith("CASH")}
    combined = ("us-gaap", "DebtLongtermAndShorttermCombinedAmount")
    assumptions = ReverseDCFAssumptions(
        target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=-0.5, upper_bound=1.0, discount_rate=0.10,
        forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20, fixed_terminal_growth=0.03,
        market_price_override=100.0,
    )
    runs = {"control_nothing_hidden": {}, "P-D": {}}
    hidden_by_issuer = {}
    for ticker, cik in sorted(s0b3.SAMPLE.items()):
        docs, chunks, metrics, identities, result = _ingest(ticker, cik, responses, accepted)
        others = defaultdict(set)
        for pair in debt_concepts - {combined}:
            for facts in ((responses[ticker].get(pair) or {}).get("units") or {}).values():
                for f in facts:
                    if f.get("start") is None:
                        others[(f["accn"], f["end"])].add(pair[1])
        hidden = {}
        for o in result.observations:
            if o.metric_id == "NET_DEBT" and _r1_standalone(o.derivation.formula):
                accn = o.observation_id.split("-NET_DEBT-")[1].rsplit("-", 3)[0]
                end = o.effective_at.date().isoformat()
                if others.get((accn, end)):
                    hidden[o.observation_id] = {"accession": accn, "end": end, "value": o.reported_value,
                                                "other_components_in_same_filing": sorted(others[(accn, end)])}
        hidden_by_issuer[ticker] = hidden
        original = metrics.research_as_of
        for label, hide in (("control_nothing_hidden", set()), ("P-D", set(hidden))):
            metrics.research_as_of = (lambda m, c, a, _o=original, _h=hide: tuple(x for x in _o(m, c, a) if x.observation_id not in _h))
            rows = []
            for as_of in s0b3.GRID:
                engine = ReverseDCFEngine(
                    metric_observations=metrics, prices=InMemoryPriceObservationRepository(docs, chunks),
                    data_health=InMemoryDataHealthRunRepository(), expectations_gaps=InMemoryExpectationsGapRepository(),
                    methodology_version="methodology_v2.4", run_id=f"CF-{ticker}-{as_of:%Y%m%d}", documents=docs,
                    period_identities=identities,
                )
                gap = engine.evaluate(company_id=ticker, security_id=f"{ticker}-SEC", as_of=as_of, assumptions=assumptions)
                notes = gap.uncertainty.notes or ""
                rows.append({"as_of": as_of.date().isoformat(), "status": gap.gap_status.value,
                             "category": s2.blocker(gap.gap_status.value, notes[:220])})
            runs[label][ticker] = rows
            metrics.research_as_of = original
    return {"runs": runs, "hidden_net_debt_observations": hidden_by_issuer}


def main() -> None:
    pages, concepts = _verified_files()
    quotes = {qid: {"spec": list(spec), **check_quote(spec, pages)} for qid, spec in QUOTES.items()}
    failed = [q for q, v in quotes.items() if not v["verified"]]
    if failed:
        raise SystemExit(f"unverified quotes: {failed}")
    baseline_raw = BASELINE.read_bytes()
    baseline = json.loads(baseline_raw)
    assigned = Counter()
    assigned_rows = defaultdict(list)
    for ticker, issuer in baseline["issuers"].items():
        derived = {(a, e): f for a, e, _v, f in issuer["net_debt_derived"]}
        for row in issuer["rows"]:
            for family, cause in assign(ticker, row, derived).items():
                assigned[f"{family}|{ticker}|{cause}"] += 1
                assigned_rows[f"{family}|{ticker}|{cause}"].append(row["as_of"])
    balance_sheets = {}
    manifest = json.loads(MANIFEST.read_text())
    for stage in manifest["stages"].values():
        for e in stage["entries"]:
            if e["kind"] == "BALANCE_SHEET" and e["local_path"]:
                raw = pages[(e["accession"], Path(e["local_path"]).name)]
                balance_sheets[f"{e['ticker']} {e['accession']} {e['form']}"] = {
                    "columns": parse_statement(raw)["columns"], "liabilities_section": liabilities_section(raw)}
    reach = coverage_reach(baseline, concepts)
    cf = counterfactual_p_d()
    control_ok = all(
        [r["status"] for r in cf["runs"]["control_nothing_hidden"][t]] == [r["engine_status"] for r in baseline["issuers"][t]["rows"]]
        and [r["category"] for r in cf["runs"]["control_nothing_hidden"][t]] == [r["primary_category_stage2"] for r in baseline["issuers"][t]["rows"]]
        for t in baseline["issuers"])
    if not control_ok:
        raise SystemExit("counterfactual control run does not reproduce the baseline")
    changes = Counter()
    changed_rows = []
    for t, rows in cf["runs"]["P-D"].items():
        for base, new in zip(baseline["issuers"][t]["rows"], rows):
            if (base["engine_status"], base["primary_category_stage2"]) != (new["status"], new["category"]):
                changes[f"{t}: {base['engine_status']}:{base['primary_category_stage2']} -> {new['status']}:{new['category']}"] += 1
                changed_rows.append({"ticker": t, "as_of": new["as_of"], "baseline": [base["engine_status"], base["primary_category_stage2"]],
                                     "P-D": [new["status"], new["category"]]})
    p_d_status = Counter(r["status"] for rows in cf["runs"]["P-D"].values() for r in rows)
    out = {
        "label": "S0 data-blocker investigation, part C (filing evidence). Read-only. Filing passages and concept data are "
                 "TODAY's retrieval (fetch_manifest.json), distinct from #24's capture; each passage is attributed to its "
                 "accession and is never treated as available before that accession's #24 availability bound.",
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "baseline_inventory_sha256": hashlib.sha256(baseline_raw).hexdigest(),
        "fetch_manifest_sha256": hashlib.sha256(MANIFEST.read_bytes()).hexdigest(),
        "quotes": quotes,
        "findings": FINDINGS,
        "row_assignment_counts": dict(sorted(assigned.items())),
        "row_assignment_dates": dict(sorted(assigned_rows.items())),
        "masked_blockers": baseline["summary"]["blockers_masked_by_the_primary_refusal"],
        "balance_sheet_liabilities_sections": balance_sheets,
        "coverage_reach_of_uncaptured_face_line_concepts": reach,
        "UNIMPLEMENTED_COUNTERFACTUAL_P_D": {
            "label": "UNIMPLEMENTED counterfactual simulation of RFC candidate P-D. Not production behaviour; nothing persisted.",
            "control_reproduces_baseline": control_ok,
            "hidden_net_debt_observations": cf["hidden_net_debt_observations"],
            "status_counts": dict(sorted(p_d_status.items())),
            "changes": dict(sorted(changes.items())), "changed_rows": changed_rows,
        },
    }
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps({"quotes_verified": len(quotes), "row_assignment_counts": out["row_assignment_counts"],
                      "coverage_reach": {t: v["rows_with_all_face_line_concepts_at_anchor"] for t, v in reach.items()},
                      "counterfactual": {k: v for k, v in out["UNIMPLEMENTED_COUNTERFACTUAL_P_D"].items()
                                         if k in ("control_reproduces_baseline", "status_counts", "changes")}}, indent=1))


if __name__ == "__main__":
    main()
