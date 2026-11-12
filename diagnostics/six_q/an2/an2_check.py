"""AN-2 Part R: verify every quote in an2_metrics.json verbatim against the rendered filing text; a company whose category has no verified quote becomes 'unresolved'."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import an2_read as a  # noqa: E402

M = json.loads((HERE / "an2_metrics.json").read_text())
bad, n = [], 0
for cik, r in M["companies"].items():
    ok = 0
    qs = [(q, False) for q in r["quotes"]] + [(fn["quote"], True) for fn in r.get("flag_notes", [])]
    for q, is_note in qs:
        n += 1
        if q["text"] in a.text(int(cik), q["doc"]):
            ok += 0 if is_note else 1
        else:
            bad.append((r["label"], q["text"][:80]))
    r["verified_quotes"] = ok
    r["final_category"] = r["category"] if ok else "unresolved"
    print(f"{r['label']:<36} {r['final_category']:<26} quotes ok {ok}/{len(r['quotes'])}")
print(f"\n{n} quotes checked, {len(bad)} not found")
for b in bad:
    print("  NOT FOUND:", b)
sys.exit(1 if bad else 0)
