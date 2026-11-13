"""CB-1: verify every quote in cb1_manual.json verbatim; ' … ' matches a run of dot leaders (prospectus tables). Also checks each
figure's digits appear in its quote. Exit 1 on any miss."""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cb1_text as c  # noqa: E402

M = json.loads((HERE / "cb1_manual.json").read_text())


def found(doc, q):
    if " … " not in q:
        return q in c.text(doc)
    pat = r"\s*\.{2,}\s*".join(re.escape(p) for p in q.split(" … "))
    return re.search(pat, c.text(doc)) is not None


def digits_ok(row):
    nums = [abs(v) for k, v in row.items() if k not in ("item", "quote") and isinstance(v, (int, float)) and v != 0]
    return all(f"{n:,}" in row["quote"] for n in nums)


bad, n = [], 0
for sec in M["figures"].values():
    rows = sec.get("rows") or [sec]
    for row in rows:
        n += 1
        if not found(sec["doc"], row["quote"]):
            bad.append(("not found", row["quote"][:90]))
        elif not digits_ok(row):
            bad.append(("figure not in quote", row.get("item"), row["quote"][:90]))
for e in M["evidence"]:
    n += 1
    if not found(e["doc"], e["quote"]):
        bad.append(("not found", e["quote"][:90]))
print(f"{n} quotes checked, {len(bad)} problems")
for b in bad:
    print("  ", b)
sys.exit(1 if bad else 0)
