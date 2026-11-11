"""DD-1 provenance check (deterministic): each recorded quote must appear verbatim in its document's normalised text,
and each listed number must appear in its quote. Failing records are dropped and listed. Writes dd1_checked.json."""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1] / "net_pilot"), str(HERE)]
import dd1  # noqa: E402


def main():
    m = json.loads((HERE / "dd1_metrics.json").read_text())
    texts = {t: dd1.doc_texts(t) for t in {r["t"] for r in m["records"]}}
    ok, bad = [], []
    for r in m["records"]:
        text = texts[r["t"]].get(r["doc"], "")
        problems = []
        for k in ("quote", "prior_quote"):
            if k in r and r[k] not in text:
                problems.append(f"{k} not found verbatim")
        problems += [f"number {n} not in quote" for n in r["numbers"] if n not in r["quote"]]
        (bad if problems else ok).append({**r, "problems": problems} if problems else r)
    out = {"checked": ok, "dropped": bad, "gaps": m.get("gaps", {})}
    (HERE / "dd1_checked.json").write_text(json.dumps(out, indent=1) + "\n")
    print("passed", len(ok), "dropped", len(bad), [(b["t"], b["metric"], b["problems"]) for b in bad])


if __name__ == "__main__":
    main()
