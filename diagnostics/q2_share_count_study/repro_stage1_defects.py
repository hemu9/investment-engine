"""Reproduces the four Stage 1 diagnostic defects against the exact Stage 1 code (commit b661ab9).

The nested pick() and claims() functions, and the Q-3 summation, are taken verbatim from analyze() in the
Stage 1 version of study.py (read with `git show`), and are exercised on synthetic rows only. No network.

    .venv/bin/python diagnostics/q2_share_count_study/repro_stage1_defects.py
"""

from __future__ import annotations

import ast
import datetime as dt
import subprocess
import sys
from decimal import Decimal, InvalidOperation
from typing import Any, Optional

STAGE1_COMMIT = "b661ab9ac71ee36f3f3fd4686e40a2c64cfd9c7a"
src = subprocess.run(["git", "show", f"{STAGE1_COMMIT}:diagnostics/q2_share_count_study/study.py"],
                     check=True, capture_output=True, text=True).stdout
tree = ast.parse(src)
analyze = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "analyze")
nested = {n.name: n for n in analyze.body if isinstance(n, ast.FunctionDef) and n.name in ("pick", "claims")}
summation = next(n for n in ast.walk(analyze) if isinstance(n, ast.Assign)
                 and any(isinstance(t, ast.Name) and t.id == "total_tagged" for t in n.targets))


def to_decimal(text: str) -> Optional[Decimal]:      # identical to Stage 1's module-level helper
    try:
        v = Decimal(text)
    except (InvalidOperation, ValueError):
        return None
    return v if v.is_finite() else None


def build(per_filing: dict) -> dict:
    ns: dict[str, Any] = {"dt": dt, "Decimal": Decimal, "Optional": Optional, "Any": Any,
                          "to_decimal": to_decimal, "per_filing": per_filing}
    module = ast.Module(body=[nested["pick"], nested["claims"]], type_ignores=[])
    exec(compile(module, "<stage1 nested functions>", "exec"), ns)
    return ns


def fact(accession, value, decimals, context="c1"):
    return {"element": "us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding", "start": "2025-01-01",
            "end": "2025-12-31", "instant": None, "unit": "shares", "nil": False, "entity_level": True, "dims": "",
            "value": value, "decimals": decimals, "context_id": context, "accession": accession}


KEY = dict(start="2025-01-01", end="2025-12-31", unit="shares")
EL = "us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding"
CUT = dt.datetime(2026, 12, 31, tzinfo=dt.timezone.utc)
lines = [f"Stage 1 code: {STAGE1_COMMIT}"]

# Defect 1: within-filing disagreement disappears from V2.
pf = {"X|A": [fact("A", "100", "0", "c1"), fact("A", "200", "0", "c2")]}
ns = build(pf)
r, why = ns["pick"](pf["X|A"], EL, **KEY)
c = ns["claims"]("X", [{"accession": "A", "form": "10-K", "bound": "2026-02-01T23:59:59-05:00"}], CUT, EL, **KEY)
lines.append(f"defect 1: pick -> {why}; claims -> claims={c['claims']}, distinct_values={c['distinct_values']}, conflict={c['conflict']}")

# Defect 2: numerically equal spellings across filings become a conflict.
pf = {"X|A": [fact("A", "100", "0")], "X|B": [fact("B", "100.0", "0")]}
ns = build(pf)
c = ns["claims"]("X", [{"accession": "A", "form": "10-K", "bound": "2026-02-01T23:59:59-05:00"},
                       {"accession": "B", "form": "10-Q", "bound": "2026-04-01T23:59:59-05:00"}], CUT, EL, **KEY)
lines.append(f"defect 2: distinct_values={c['distinct_values']}, conflict={c['conflict']}")

# Defect 3: precision depends on document order.
a, b = fact("A", "100", "0", "c1"), fact("A", "100", "-2", "c2")
ns = build({})
first = ns["pick"]([a, b], EL, **KEY)[0]["decimals"]
reversed_ = ns["pick"]([b, a], EL, **KEY)[0]["decimals"]
lines.append(f"defect 3: decimals used = {first!r} in one order, {reversed_!r} in the reverse order")

# Defect 4: overlapping increment concepts are summed (statement taken verbatim from Stage 1).
tagged_inc = {"Q-3 IncrementalCommonSharesAttributableToShareBasedPaymentArrangements": "3000000",
              "Q-3 WeightedAverageNumberDilutedSharesOutstandingAdjustment": "3000000"}
ns = {"Decimal": Decimal, "tagged_inc": tagged_inc}
exec(compile(ast.Module(body=[summation], type_ignores=[]), "<stage1 summation>", "exec"), ns)
lines.append(f"defect 4: two concepts tagging the same 3,000,000 increment -> tagged_sum={ns['total_tagged']} "
             f"(derived diluted-minus-basic 3,000,000 would show a difference of {Decimal(3000000) - ns['total_tagged']})")

out = "\n".join(lines)
print(out)
if len(sys.argv) > 1:
    open(sys.argv[1], "w").write(out + "\n")
