"""Q2 Stage 2 pilot: citation check for the appended source-check memo (local files only; no network, no model).

    .venv/bin/python diagnostics/q2_share_count_study/stage2_pilot/source_check.py

Every citation in execution/SOURCE_CHECK_MEMO.md names a hash-verified local file, a byte range [start, end) and
the raw text that range must equal or contain. This script re-reads each file, checks its sha256 and checks each
range. It writes execution/source_check_results.json (no source text) and exits non-zero on any failure.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
RAW2 = "data/q2_share_count_study/stage2_raw/"
RAW1 = "data/q2_share_count_study/raw/"
FILES = {
    "MCD-HTM": (RAW2 + "mcd-20251231.htm", "204f5c6d1b107a3d7051f677d53025806bc2aedba86bb47273b5e5c125e1856f"),
    "MCD-INS": (RAW1 + "ac8ef07147a41f56_mcd-20251231_htm.xml", "ac8ef07147a41f566f1cb45c880fd4ef384c7270145c4b50d4b4bae7e413ebc3"),
    "WMT-HTM": (RAW2 + "wmt-20260131.htm", "d7b8c30d97d196dbcabaaa57f745aa1010172cb517ba33bfff4f2047b5ad0589"),
    "WMT-INS": (RAW1 + "07c72faa90cf8515_wmt-20260131_htm.xml", "07c72faa90cf8515eb1ff1ca264361ca8741c2663202d2f5a25ff9c694f4ef67"),
    "JNJ-HTM": (RAW2 + "jnj-20251228.htm", "934f56d396c7831f713f051c993b7e3cdba6ae50fff2b274473095f038e41ab7"),
    "JNJ-INS": (RAW1 + "37d6dddc840c2dc7_jnj-20251228_htm.xml", "37d6dddc840c2dc70cbb41d1d9fbfca17bdf0a0f3ae9cac4593b3b7c655937c9"),
}

# (id, file key, start, end, kind, expected): kind "equals" compares the whole range; "contains" requires every string.
CITATIONS = [
    # MCD
    ("M-1", "MCD-HTM", 912374, 913735, "contains", ["In millions, except per share data", "Years ended December"]),
    ("M-2", "MCD-HTM", 960828, 962924, "contains", ["Weighted-average shares outstanding"]),
    ("M-3", "MCD-HTM", 961348, 961505, "equals", '<ix:nonFraction unitRef="shares" contextRef="c-1" decimals="1" name="us-gaap:WeightedAverageNumberOfSharesOutstandingBasic" id="f-110">713.4</ix:nonFraction>'),
    ("M-4", "MCD-HTM", 962924, 965005, "contains", ["Weighted-average shares outstanding"]),
    ("M-5", "MCD-HTM", 963427, 963596, "equals", '<ix:nonFraction unitRef="shares" contextRef="c-1" decimals="1" name="us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding" scale="0" id="f-113">716.4</ix:nonFraction>'),
    ("M-6", "MCD-HTM", 962054, 962221, "contains", ['contextRef="c-4"', 'scale="0"', ">718.3<"]),
    ("M-7", "MCD-HTM", 962631, 962798, "contains", ['contextRef="c-5"', 'scale="0"', ">727.9<"]),
    ("M-8", "MCD-HTM", 964129, 964298, "contains", ['contextRef="c-4"', 'scale="0"', ">721.9<"]),
    ("M-9", "MCD-HTM", 964717, 964876, "equals", '<ix:nonFraction unitRef="shares" contextRef="c-5" decimals="1" name="us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding" id="f-115">732.3</ix:nonFraction>'),
    ("M-10", "MCD-HTM", 1418886, 1420731, "contains", ["Diluted weighted-average shares include weighted-average shares outstanding plus the dilutive effect of share-based compensation calculated using the treasury stock method, of (in millions of shares): 2025&#8211;"]),
    ("M-11", "MCD-HTM", 1419359, 1419546, "equals", '<ix:nonFraction unitRef="shares" contextRef="c-1" decimals="-5" name="us-gaap:IncrementalCommonSharesAttributableToShareBasedPaymentArrangements" scale="6" id="f-600">3.0</ix:nonFraction>'),
    ("M-12", "MCD-HTM", 3940, 4203, "contains", ['id="c-1"', "2025-01-01", "2025-12-31"]),
    ("M-13", "MCD-INS", 151953, 152127, "contains", ['contextRef="c-1"', 'decimals="1"', ">713.4<"]),
    ("M-14", "MCD-INS", 152490, 152668, "contains", ['contextRef="c-1"', 'decimals="1"', ">716.4<"]),
    ("M-15", "MCD-INS", 573782, 574003, "contains", ['contextRef="c-1"', 'decimals="-5"', ">3000000.0<"]),
    # WMT
    ("W-1", "WMT-HTM", 1122944, 1124962, "contains", ["(Amounts in millions)", 'rowspan="2"', "Common Stock"]),
    ("W-2", "WMT-HTM", 1124962, 1127033, "contains", [">Shares<", ">Amount<"]),
    ("W-3", "WMT-HTM", 1255646, 1261709, "contains", ["Balances as of January"]),
    ("W-4", "WMT-HTM", 1256187, 1256368, "equals", '<ix:nonFraction unitRef="shares" contextRef="c-56" decimals="-6" name="us-gaap:CommonStockSharesOutstanding" format="ixt:num-dot-decimal" scale="6" id="f-367">7,969</ix:nonFraction>'),
    ("W-5", "WMT-HTM", 24663, 25035, "contains", ['id="c-56"', "StatementEquityComponentsAxis", "CommonStockMember", "2026-01-31"]),
    ("W-6", "WMT-HTM", 43717, 44086, "contains", ['id="c-104"', "StatementClassOfStockAxis", "CommonStockMember", "2026-01-31"]),
    ("W-7", "WMT-HTM", 44086, 44455, "contains", ['id="c-105"', "StatementClassOfStockAxis", "CommonStockMember", "2025-01-31"]),
    ("W-8", "WMT-HTM", 1483750, 1484291, "contains", ['contextRef="c-104" decimals="-8" name="us-gaap:SharesIssued" scale="9"', 'contextRef="c-104" decimals="-8" name="us-gaap:SharesOutstanding" scale="9"', 'contextRef="c-105" decimals="-8" name="us-gaap:SharesIssued" scale="9"', 'contextRef="c-105" decimals="-8" name="us-gaap:SharesOutstanding" scale="9" id="f-626">8.0<']),
    ("W-9", "WMT-HTM", 1484291, 1484372, "contains", ["billion were issued and outstanding as of January&#160;31, 2026 and 2025"]),
    ("W-10", "WMT-HTM", 1482859, 1507343, "contains", ['<ix:continuation id="f-618-1"', 'id="f-626">8.0<']),
    ("W-11", "WMT-INS", 592344, 592496, "contains", ["us-gaap:SharesOutstanding", 'contextRef="c-104"', 'decimals="-8"', ">8000000000.0<"]),
    ("W-12", "WMT-INS", 242909, 243056, "contains", ['contextRef="c-56"', 'decimals="-6"', ">7969000000<"]),
    ("W-13", "WMT-INS", 175382, 175533, "contains", ["dei:EntityCommonStockSharesOutstanding", 'contextRef="c-13"', ">7972402501<"]),
    ("W-14", "WMT-INS", 5847, 6073, "contains", ['id="c-13"', "2026-03-11"]),
    # JNJ
    ("J-1", "JNJ-HTM", 2560277, 2560480, "contains", ["The following is a reconciliation of basic net earnings per share to diluted net earnings per share for the fiscal years ended December&#160;28, 2025"]),
    ("J-2", "JNJ-HTM", 2561186, 2562177, "contains", ["(In Millions Except Per Share Amounts)", ">2025<", ">2024<", ">2023<"]),
    ("J-3", "JNJ-HTM", 2567433, 2569000, "contains", ["Average shares outstanding"]),
    ("J-4", "JNJ-HTM", 2567909, 2568109, "equals", '<ix:nonFraction unitRef="shares" contextRef="c-1" decimals="-5" name="us-gaap:WeightedAverageNumberOfSharesOutstandingBasic" format="ixt:num-dot-decimal" scale="6" id="f-1907">2,407.4</ix:nonFraction>'),
    ("J-5", "JNJ-HTM", 2569000, 2570543, "contains", ["Potential shares exercisable under stock option plans"]),
    ("J-6", "JNJ-HTM", 2569484, 2569674, "equals", '<ix:nonFraction unitRef="shares" contextRef="c-1" decimals="-5" name="us-gaap:IncrementalCommonSharesAttributableToShareBasedPaymentArrangements" scale="6" id="f-1910">124.1</ix:nonFraction>'),
    ("J-7", "JNJ-HTM", 2570543, 2572280, "contains", ["Less: shares repurchased under treasury stock method"]),
    ("J-8", "JNJ-HTM", 2571032, 2571207, "equals", '(<ix:nonFraction unitRef="shares" contextRef="c-1" decimals="-5" name="jnj:SharesWhichCouldBeRepurchasedUnderTreasuryStockMethod" scale="6" id="f-1913">102.1</ix:nonFraction>)'),
    ("J-9", "JNJ-HTM", 2572280, 2574081, "contains", ["Adjusted average shares outstanding"]),
    ("J-10", "JNJ-HTM", 2572860, 2573062, "equals", '<ix:nonFraction unitRef="shares" contextRef="c-1" decimals="-5" name="us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding" format="ixt:num-dot-decimal" scale="6" id="f-1916">2,429.4</ix:nonFraction>'),
    ("J-11", "JNJ-HTM", 5374, 5637, "contains", ['id="c-1"', "2024-12-30", "2025-12-28"]),
    ("J-12", "JNJ-HTM", 11121, 11385, "contains", ['id="c-17"', "2024-01-01", "2024-12-29"]),
    ("J-13", "JNJ-HTM", 11385, 11649, "contains", ['id="c-18"', "2023-01-02", "2023-12-31"]),
    ("J-14", "JNJ-HTM", 211853, 212118, "contains", ['id="c-429"', "2022-01-03", "2023-01-01"]),
    ("J-15", "JNJ-HTM", 2579751, 2580217, "contains", ["(Shares in Millions)"]),
    ("J-16", "JNJ-HTM", 2581052, 2581270, "contains", ['contextRef="c-1"', 'format="ixt:fixed-zero"', 'scale="0"', 'decimals="2"']),
    ("J-17", "JNJ-HTM", 2581766, 2581958, "contains", ['contextRef="c-17"', 'scale="0"', ">54.1<"]),
    ("J-18", "JNJ-HTM", 2582448, 2582641, "contains", ['contextRef="c-429"', 'scale="0"', ">43.0<"]),
    ("J-19", "JNJ-INS", 2664402, 2664590, "contains", ["jnj:SharesWhichCouldBeRepurchasedUnderTreasuryStockMethod", 'contextRef="c-1"', ">102100000<"]),
    ("J-20", "JNJ-INS", 2663673, 2663895, "contains", ['contextRef="c-1"', ">124100000<"]),
]


def main() -> None:
    data, results, ok_all = {}, [], True
    for key, (rel, sha) in FILES.items():
        b = (REPO / rel).read_bytes()
        got = hashlib.sha256(b).hexdigest()
        if got != sha:
            raise SystemExit(f"{key}: sha256 {got} != {sha}")
        data[key] = b
    for cid, key, start, end, kind, expected in CITATIONS:
        seg = data[key][start:end].decode("utf-8")
        ok = seg == expected if kind == "equals" else all(s in seg for s in expected)
        ok_all &= ok
        results.append({"id": cid, "file": FILES[key][0], "sha256": FILES[key][1], "start": start, "end": end,
                        "check": kind, "ok": ok})
    out = HERE / "execution" / "source_check_results.json"
    out.write_text(json.dumps({"citations": results, "all_ok": ok_all}, indent=2) + "\n")
    print(f"{sum(r['ok'] for r in results)} of {len(results)} citations verified")
    for r in results:
        if not r["ok"]:
            print("FAILED", r["id"])
    if not ok_all:
        sys.exit(1)


if __name__ == "__main__":
    main()
