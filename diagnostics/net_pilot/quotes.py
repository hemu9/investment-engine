"""NET pilot: build `quotes.json`, the verbatim source passages the dossier cites.

Each quote is cut mechanically from the whitespace-normalized deterministic
rendering (`textify.render`) of a manifest-verified raw document, between a
start anchor and an end anchor (inclusive). Nothing is typed by hand.
`source_check.py` re-verifies every quote against the raw bytes.

    python3 -I diagnostics/net_pilot/quotes.py
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sec_fetch as sf  # noqa: E402
import textify  # noqa: E402

OUT = sf.HERE / "quotes.json"
K25 = "0001477333-26-000016/cloud-20251231.htm"
K25A = "0001477333-26-000026/cloud-20251231.htm"
Q326 = "0001477333-26-000061/cloud-20260930.htm"
K22 = "0001477333-23-000017/cloud-20221231.htm"
R326 = "0001477333-26-000060/q326exhibit991.htm"
K8A = "0001477333-26-000035/cloud-20260507.htm"
# Earnings-release exhibits used by v003 §14 (Q3 2026's is R326 above).
R423 = "0001477333-24-000004/q423exhibit991.htm"
R124 = "0001477333-24-000048/q124exhibit991.htm"
R224 = "0001477333-24-000069/q224exhibit991.htm"
R324 = "0001477333-24-000083/q324exhibit991.htm"
R424 = "0001477333-25-000017/q424exhibit991.htm"
R125 = "0001477333-25-000081/q125exhibit991.htm"
R225 = "0001477333-25-000136/q225exhibit991.htm"
R325 = "0001477333-25-000140/q325exhibit991.htm"
R425 = "0001477333-26-000008/q425exhibit991.htm"
R126 = "0001477333-26-000033/q126exhibit991.htm"
R226 = "0001477333-26-000053/q226exhibit991.htm"
# Pre-cutoff documents used by the NET-4 retrospectives (T1 and T2).
Q325 = "0001477333-25-000141/cloud-20250930.htm"
K24 = "0001477333-25-000043/cloud-20241231.htm"
Q226 = "0001477333-26-000054/cloud-20260630.htm"

SPECS = [
    ("Q01", K8A, "On May 7, 2026, the Company announced a plan", "between $35 million and $40 million."),
    ("Q02", K8A, "This Amendment is being filed solely to correct", "of the Original Form 8-K."),
    ("Q03", Q326, "On May 7, 2026, the Company announced a plan (the Plan)", "The Plan was substantially completed as of September 30, 2026."),
    ("Q04", K25A, "Furthermore, this Amendment does not change any previously reported financial results", "at the time the 2025 Annual Report was filed."),
    ("Q05", K25, "Today, our network spans more than 330 cities", "including major ISPs, cloud services, and enterprises."),
    ("Q06", K25, "We have chosen to utilize this idle capacity", "reduces our co-location and bandwidth costs."),
    ("Q07", K25, "our ongoing deployment of graphics processing units (GPUs)", "build performant AI into their applications natively."),
    ("Q08", K25, "No single customer accounted for more than 10% of our revenue", "2023, 2024, or 2025."),
    ("Q09", K25, "We compete in the market for network services primarily across three categories:", "three categories:"),
    ("Q10", K25, "In addition, we believe we are increasingly competing with public cloud vendors", "not previously possible on the traditional public cloud."),
    ("Q11", Q326, "The subscription and support term contracts for our contracted customers typically range", "subscription and support term contracts are typically monthly."),
    ("Q12", Q326, "Usage-based consideration is primarily related to fees charged", "excess bandwidth"),
    ("Q13", Q326, "Cost of revenue increased by $79.0 million, or 54%,", "due to an increase in server acquisitions and deployments."),
    ("Q14", Q326, "Gross margin decreased to 71% from 74%", "primarily due to the increases in costs mentioned above."),
    ("Q15", Q326, "In August 2026, the Company issued $2,500.0 million aggregate principal amount", "initial conversion price of approximately $496.94 per share"),
    ("Q16", Q326, "The 2030 Notes are convertible at an initial conversion rate", "approximately $247.67 per share"),
    ("Q17", Q326, "The 2031 Capped Calls each have an initial cap price", "shares of the Company's Class A common stock."),
    ("Q18", R326, "Third quarter revenue totaled $782.5 million", "increase of 39% year-over-year"),
    ("Q19", R326, "Free cash flow was $82.1 million", "in the third quarter of 2025."),
    ("Q20", R326, "Cash, cash equivalents, and available-for-sale securities were $5,128.7 million", "as of September 30, 2026."),
    ("Q21", R326, "For the full year fiscal 2026, we expect:", "Total revenue of $2,963.0 to $2,964.0 million"),
    ("Q22", R326, "Delivered Current RPO year-over-year growth of 37%", "growth of 37%"),
    ("Q23", R326, "We have built the development platform for the AI-powered Internet", "continue to rely on Cloudflare for protection."),
    ("Q24", Q326, "Channel partners | $ | 247,442", "Direct customers | 535,071 | | | 68 | % | | 412,168 | | | 73 | %"),
    ("Q25", K25A, "All executive officers and directors as a group (11 persons)", "51.4 | %"),
    ("Q26", K25, "As of December 31, 2025, our directors, executive officers, and holders of more than 5%", "voting power of our capital stock"),
    ("Q27", K25, "Our Class B common stock has 10 votes per share", "one vote per share."),
    ("Q28", R326, "Class A common stock; $0.001 par value;", "September 30, 2026 and December 31, 2025, respectively"),
    ("Q29", R326, "Capitalized internal-use software | (31,720)", "(21,158)"),
    ("Q30", R326, "Weighted-average shares used in computing non-GAAP net income per share attributable to common stockholders, diluted", "376,461 | | | 375,098"),
    ("Q31", R326, "Total legal reserve and settlements | $ | 10,667", "10,667"),
    ("Q32", K25, "Revenue increased by $498.3 million, or 30%,", "for the three months ended December 31, 2025."),
    ("Q33", R326, "Total stock-based compensation and related employer payroll taxes | $ | 174,103", "357,587"),
    ("Q34", R326, "Class B common stock; $0.001 par value;", "September 30, 2026 and December 31, 2025, respectively"),
    ("Q36", Q326, "In June 2025, the Company issued $2,000.0 million aggregate principal amount", "(the 2030 Notes, and together with the 2031 Notes, the Notes)"),
    ("Q37", Q326, "2030 Capped Calls each have an initial cap price of approximately $469.73", "$469.73"),
    ("Q38", R326, "Repayments of convertible senior notes | (1,293,750)", "(1,293,750)"),
    ("Q39", R326, "Free cash flow | $ | 82,080 | | | $ | 74,971 | | | $ | 222,538", "161,118"),
    ("Q40", R326, "Revenue | $ | 782,513 | | | $ | 562,027 | | | $ | 2,118,329", "1,553,430"),
    ("Q41", K22, "dollar-based net retention rates remaining over 120%", "during the four quarters ended December 31, 2022"),
    ("Q42", Q326, "United States | $ | 407,912 | | | 52 | %", "Other | 60,711 | | | 8 | %"),
    ("Q43", R326, "Asset acquisitions and business combinations, net of cash acquired | (74,330)", "(6,462)"),
    ("Q44", R326, "Weighted-average shares used in computing net loss per share attributable to common stockholders, basic | | 357,126", "347,519"),
    ("Q45", K25A, "Greater than 5% Stockholders: Capital World Investors", "BlackRock, Inc.(12) | 16,649,551 | | 5.2 | %"),
    ("Q46", K25, "Outstanding as of December 31, 2023 | 10,894", "Outstanding as of December 31, 2025 | 10,331 | | | $ | 106.84"),
    ("Q47", Q326, "2026 Notes | — | | | 6,762 | 2030 Notes | 8,075", "Total | 26,492 | | | 32,492"),
    ("Q48", Q326, "the total unrecognized stock-based compensation expense related to unvested RSUs and PSUs was $1,122.3 million", "weighted-average period of 2.9 years."),
    ("Q49", Q326, "Upon conversion, the Company will pay or deliver, as the case may be, cash, shares", "It is the Company’s current intent to settle the principal amount of 2031 Notes in cash."),
    ("Q50", Q326, "The 2030 Capped Calls each have an initial strike price of approximately $247.67", "initial cap price of approximately $469.73 per share"),
    ("Q51", R326, "Interest income | 45,363 | | | 42,529 | | | 125,461", "89,334"),
    ("Q52", R326, "Net accretion of discounts and amortization of premiums on available-for-sale securities | (16,509)", "(21,544)"),
    ("Q53", R326, "Stock-based compensation expense | 441,742", "327,829"),
    ("Q54", Q326, "unrecognized stock-based compensation expense related to the Performance Options that is expected", "weighted-average period of 2.4 years."),
    ("Q35", Q326, "The increase in revenue was primarily due to the addition of new paying customers", "as well as the expansion within our existing p"),
    # Added for dossier v003 §14 (2026-11-09). Q01–Q54 are unchanged.
    ("Q55", K25, "To calculate dollar-based net retention rate for a quarter, we compare", "excludes Annualized Revenue from new customers in the current period."),
    ("Q56", K25, "Our dollar-based net retention rate excludes professional services", "an important source of incremental growth."),
    ("Q57", K25, "To measure Annualized Revenue at the end of a quarter, we take the sum of revenue", "multiply that amount by four."),
    ("Q58", K25, "While we continue to grow customers across all sizes, over time, our large customers", "an increasing share of our revenue."),
    ("Q59", K25A, "No Annual Cash Bonus Program", "an annual cash bonus program for our named executive officers."),
    ("Q60", K25A, "Each PSU award is comprised of six separate tranches", "within seven years of the February 5, 2025 grant date"),
    ("Q61", K25A, "The Stock Price Goals and the percentage of total shares subject to the PSU awards", "43,778 | | 579.00"),
    ("Q62", R423, "Revenue | $ | 362,473", "274,700"),
    ("Q63", R124, "Revenue | $ | 378,602", "290,175"),
    ("Q64", R224, "Revenue | $ | 400,996", "308,494"),
    ("Q65", R324, "Revenue | $ | 430,082", "335,603"),
    ("Q66", R424, "Revenue | $ | 459,946", "362,473"),
    ("Q67", R125, "Revenue | $ | 479,087", "378,602"),
    ("Q68", R225, "Revenue | $ | 512,316", "400,996"),
    ("Q69", R325, "Revenue | $ | 562,027", "430,082"),
    ("Q70", R425, "Revenue | $ | 614,507", "459,946"),
    ("Q71", R126, "Revenue | $ | 639,755", "479,087"),
    ("Q72", R226, "Revenue | $ | 696,061", "512,316"),
    # Added for NET-4 (2026-11-10). Each is cut from a document accepted at or before T1
    # (Q73–Q96) or T2 (Q97–Q105); source_check C8 verifies this for every retrospective citation.
    ("Q73", Q325, "To calculate dollar-based net retention rate for a quarter, we compare", "excludes Annualized Revenue from new customers in the current period."),
    ("Q74", Q325, "Our dollar-based net retention rate excludes professional services", "an important source of incremental growth."),
    ("Q75", Q325, "To measure Annualized Revenue at the end of a quarter, we take the sum of revenue", "multiply that amount by four."),
    ("Q76", Q325, "The number of paying customers with Annualized Revenue greater than $100,000 was 4,009 and 3,265", "as of September 30, 2025 and September 30, 2024, respectively."),
    ("Q77", Q325, "Cost of revenue increased by $50.3 million, or 52%,", "due to an increase in server acquisitions and deployments."),
    ("Q78", Q325, "Gross margin decreased to 74% from 78%", "primarily due to the increases in costs mentioned above."),
    ("Q79", Q325, "In June 2025, the Company issued $2,000.0 million aggregate principal amount", "(the 2030 Notes)."),
    ("Q80", Q325, "The 2030 Notes are convertible at an initial conversion rate", "approximately $247.67 per share"),
    ("Q81", Q325, "The 2030 Capped Calls each have an initial cap price of approximately $469.73", "approximately 8.1 million shares of the Company's Class A common stock."),
    ("Q82", Q325, "It is the Company’s current intent to settle the principal amount of 2030 Notes in cash.", "2030 Notes in cash."),
    ("Q83", Q325, "The subscription and support term contracts for our contracted customers typically range", "subscription and support term contracts are typically monthly."),
    ("Q84", R325, "Free cash flow was $75.0 million", "in the third quarter of 2024."),
    ("Q85", R325, "Free cash flow | $ | 74,971", "119,161"),
    ("Q86", R325, "Cash, cash equivalents, and available-for-sale securities were $4,043.5 million", "as of September 30, 2025."),
    ("Q87", R325, "For the full year fiscal 2025, we expect:", "Total revenue of $2,142.0 to $2,143.0 million"),
    ("Q88", R325, "Class A common stock; $0.001 par value;", "September 30, 2025 and December 31, 2024, respectively"),
    ("Q89", R325, "Class B common stock; $0.001 par value;", "September 30, 2025 and December 31, 2024, respectively"),
    ("Q90", R325, "Stock-based compensation expense | 327,829", "243,969"),
    ("Q91", R325, "Weighted-average shares used in computing non-GAAP net income per share attributable to common stockholders, diluted", "356,789"),
    ("Q92", K24, "We have chosen to utilize this idle capacity", "reduces our co-location and bandwidth costs."),
    ("Q93", K24, "In addition, we believe we are increasingly competing with public cloud vendors", "not previously possible on the traditional public cloud."),
    ("Q94", K24, "As of December 31, 2024, our directors, executive officers, and holders of more than 5%", "approximately 52.8% of the voting power of our capital stock."),
    ("Q95", R424, "Free cash flow | $ | 47,754", "119,464"),
    ("Q96", K24, "Our Class B common stock has 10 votes per share", "one vote per share."),
    ("Q97", R226, "Free cash flow was $56.4 million", "in the second quarter of 2025."),
    ("Q98", R226, "Free cash flow | $ | 56,384", "86,147"),
    ("Q99", R226, "Cash, cash equivalents, and available-for-sale securities were $4,162.8 million", "as of June 30, 2026."),
    ("Q100", R226, "For the full year fiscal 2026, we expect:", "Total revenue of $2,864.0 to $2,870.0 million"),
    ("Q101", R226, "Class A common stock; $0.001 par value;", "June 30, 2026 and December 31, 2025, respectively"),
    ("Q102", R226, "Class B common stock; $0.001 par value;", "June 30, 2026 and December 31, 2025, respectively"),
    ("Q103", Q226, "Cost of revenue increased by $67.9 million, or 53%,", "due to an increase in server acquisitions and deployments."),
    ("Q104", Q226, "Gross margin decreased to 72% from 75%", "primarily due to the increases in costs mentioned above."),
    ("Q105", R425, "Free cash flow | $ | 99,444", "166,915"),
    # Added for dossier v004 (2026-11-10): facts NET-3 reported, now cut from the filings themselves.
    ("Q106", Q326, "Outstanding and unsettled RSUs and PSUs | 8,614", "10,331"),
    ("Q107", Q326, "In October 2026, the Company entered into several large compute and co-location agreements", "contract terms ranging between 3 and 10 years."),
    ("Q108", Q326, "Sales and marketing expenses increased by $101.7 million, or 43%,", "including an increase of $27.2 million in stock-based compensation expense."),
    ("Q109", Q326, "The total purchase consideration included (i) $98.7 million in shares", "net of $11.3 million of cash acquired."),
    ("Q110", Q326, "The premium paid for the purchase of the 2031 Capped Calls of $259.5 million", "reduction to additional paid-in capital"),
    ("Q111", Q326, "The premium paid for the purchase of the 2030 Capped Calls of $283.4 million", "reduction to additional paid-in capital"),
    ("Q112", K25, "As of December 31, 2025, the Company had federal and state net operating loss carryforwards of $1,859.1 million", "begin to expire in 2029 and 2027, respectively."),
    ("Q113", K25, "The 2030 Capped Calls initially cover", "approximately 8.1 million shares of the Company's Class A common stock."),
    ("Q114", K25, "It is the Company’s current intent to settle the principal amount of 2030 Notes in cash.", "2030 Notes in cash."),
]


def rendered(doc: str) -> str:
    raw = sf.load_verified(f"data/net_pilot/raw/sec/filings/{doc}")
    return re.sub(r"\s+", " ", textify.render(raw))


def main() -> None:
    cache: dict[str, str] = {}
    quotes, missing = [], []
    for qid, doc, start, end in SPECS:
        text = cache.setdefault(doc, rendered(doc))
        i = text.find(start)
        j = text.find(end, i) if i >= 0 else -1
        if i < 0 or j < 0:
            missing.append(qid)
            continue
        quotes.append({"id": qid, "accn": doc.split("/")[0], "document": doc.split("/")[1], "quote": text[i:j + len(end)]})
    OUT.write_text(json.dumps(quotes, indent=1, ensure_ascii=False) + "\n")
    print(f"{len(quotes)} quotes written; missing anchors: {missing or 'none'}")
    if missing:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
