"""GD-1 provenance check (deterministic): quotes verbatim in the normalised exhibit text; numbers inside quotes. Writes gd1_checked.json."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
import gd1  # noqa: E402


def main():
    m = json.loads((HERE / "gd1_metrics.json").read_text())
    texts = {t: gd1.text(t) for t in {r["t"] for r in m["records"]}}
    ok, bad = [], []
    for r in m["records"]:
        probs = ([] if r["quote"] in texts[r["t"]] else ["quote not found verbatim"]) + [f"number {n} not in quote" for n in r["numbers"] if n not in r["quote"]]
        (bad if probs else ok).append({**r, "problems": probs} if probs else r)
    (HERE / "gd1_checked.json").write_text(json.dumps({"checked": ok, "dropped": bad}, indent=1) + "\n")
    print("passed", len(ok), "dropped", len(bad), [(b["t"], b["metric"], b["problems"]) for b in bad])


if __name__ == "__main__":
    main()
