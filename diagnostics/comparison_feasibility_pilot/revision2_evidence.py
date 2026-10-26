"""Comparison feasibility pilot, Revision 2 evidence (offline preparation; synthetic only; 2026-10-25 UTC).

Part 0. Pins the Revision 1 artifacts (workflow.py, fixtures.py, output.txt) by sha256 and reproduces output.txt.
Part 1. Runs each Revision 2 regression scenario on the pinned Revision 1 diagnostic and on Revision 2. Applies
        Revision 2's independent audits to both: they read the fixtures and the request ledger, not the engine's
        own declarations.
Part 2. Re-runs every original synthetic scenario through Revision 2 and lists every changed row, classified as a
        repaired finding or left unexplained (none may be). Revision 1 priced an undeclared source at $0 by default;
        that implicit assumption is declared explicitly for the re-run, granting no new spending permission.
Run from the repository root:  python3 -I diagnostics/comparison_feasibility_pilot/revision2_evidence.py
"""
import copy
import hashlib
import io
import os
import socket
import sys
from contextlib import redirect_stdout

HERE = "diagnostics/comparison_feasibility_pilot"
PINNED = {"workflow.py": "bf2266df733d4702daadfd9deee58b60290a389be771bf3ad82fdf48d5dfbd3a",
          "fixtures.py": "391af1d82af68d481f432c7d6415aaaf135b0cc4130b81f3a68deb770d55d95f",
          "output.txt": "bb7a25df16960d4ed72a40f1e3cfe79670e165192ab32a8c2231a9834924e7de"}
for name, sha in PINNED.items():
    got = hashlib.sha256(open(os.path.join(HERE, name), "rb").read()).hexdigest()
    assert got == sha, f"Revision 1 artifact changed: {name} {got}"
sys.path.insert(0, HERE)
import fixtures as f1             # noqa: E402
import fixtures_r2 as f2          # noqa: E402
import workflow as r1             # noqa: E402
import workflow_r2 as r2          # noqa: E402

SOURCES = ("SEC", "CAL", "PRICE")


def blocked(*a, **k):
    raise RuntimeError("network access is blocked")


def part0(out):
    out.append("Part 0. Revision 1 artifacts are byte-identical to their pinned hashes, and output.txt reproduces")
    for name, sha in PINNED.items():
        out.append(f"  {name:12s} sha256 {sha[:16]}... unchanged")
    assert r1.run_all() == open(os.path.join(HERE, "output.txt")).read(), "Revision 1 output does not reproduce"
    out.append("  workflow.py run_all() == output.txt")


def run_or_raise(mod, scen):
    try:
        return mod.Run(copy.deepcopy(scen)).run(), None
    except Exception as e:                                           # Revision 1 may raise; the type is the result
        return None, type(e).__name__


def audit_failures(run):
    fails = []
    for audit in r2.AUDITS:
        try:
            audit(run)
        except AssertionError as e:
            fails.append(f"{audit.__name__}: {e.args[0][0]}")
    return fails


def part1(out):
    out.append("\nPart 1. Regression scenarios: Revision 1 (pinned) against Revision 2; independent audits on both")
    for scen in f2.SCENARIOS:
        out.append(f"  {scen['id']}: {scen['title']}")
        s1 = copy.deepcopy(scen)
        if scen["id"] in ("RA", "RB", "RC"):
            # Revision 1 stops even free requests under a $0 budget (R2-D). Its own $0 convention (fixtures.GENEROUS,
            # aggregate_cost 0.0001) is used for these Revision 1 runs, so that R2-D does not mask R2-A to R2-C.
            s1["limits"]["aggregate_cost"] = f1.GENEROUS["aggregate_cost"]
            out.append(f"    (Revision 1 run with aggregate_cost {f1.GENEROUS['aggregate_cost']}, its own $0 convention, "
                       "so that R2-D does not mask this defect)")
        a, err = run_or_raise(r1, s1)
        b, _ = run_or_raise(r2, scen)
        r2.check(b)
        assert not audit_failures(b), (scen["id"], audit_failures(b))
        for cid, exp in scen["expect"].items():
            rows = sorted(set(exp.get("rows", {})) | set(exp.get("history", {})))
            for row in rows:
                va = "raises " + err if err else " -> ".join(c for _, c, _ in a.state[cid]["rows"][row])
                vb = " -> ".join(c for _, c, _ in b.state[cid]["rows"][row])
                out.append(f"    {cid} {row:18s} R1 {va}")
                out.append(f"    {'':3s} {'':18s} R2 {vb}")
            if "spent" in exp:
                out.append(f"    {cid} spent: R1 {'raises ' + err if err else round(a.res.agg_cost, 6)}; "
                           f"R2 {round(b.res.agg_cost, 6)} (authorized {scen['limits']['aggregate_cost']})")
            for item in exp.get("items_absent", ()):
                fa = None if err else any(e[3] == cid and e[4] == item for e in a.ledger)
                out.append(f"    {cid} {item} requested: R1 {fa}; R2 False")
        out.append(f"    independent audits on R1: {('raises ' + err) if err else (audit_failures(a) or 'none fail')}")
        out.append("    independent audits on R2: none fail; expectations hold")


def explain(row, d2, st2):
    if "no source dependency declared" in d2:
        return "repaired (R2-A): an R2 item with no declared source is no longer assessed"
    if row == "PRICE_NC1" and "cost" in st2["unfinished"].get("M4", set()):
        return "repaired (R2-D): a known cost above the remainder is refused before the request starts"
    return None


def part2(out):
    out.append("\nPart 2. Every original synthetic scenario through Revision 2 (Revision 1's implicit $0 source cost "
               "declared explicitly)")
    total, changed = 0, 0
    for scen in f1.SCENARIOS:
        s2 = copy.deepcopy(scen)
        s2["cost"] = {src: scen["cost"].get(src, 0.0) for src in SOURCES}
        a, _ = run_or_raise(r1, scen)
        b, err = run_or_raise(r2, s2)
        assert err is None, (scen["id"], err)
        assert not audit_failures(b), (scen["id"], audit_failures(b))
        req_a = [(e[2], e[3], e[4], e[5], e[6]) for e in a.ledger]
        req_b = [(e[2], e[3], e[4], e[5], e[6]) for e in b.ledger]
        lines = []
        for cid in a.state:
            for row in r1.ROWS:
                total += 1
                ca, cb = a.state[cid]["rows"][row][-1][1], b.state[cid]["rows"][row][-1][1]
                if ca != cb:
                    changed += 1
                    why = explain(row, b.state[cid]["rows"][row][-1][2], b.state[cid])
                    assert why, ("unexplained change", scen["id"], cid, row, ca, cb)
                    lines.append(f"    {cid} {row:18s} {ca} -> {cb}: {why}")
        diff = [x for x in req_b if x not in req_a] + [x for x in req_a if x not in req_b]
        out.append(f"  {scen['id']}: {len(lines)} changed rows; request ledger "
                   f"{'identical' if req_a == req_b else f'differs in {len(diff)} entries: {diff}'}")
        out += lines
    out.append(f"  {changed} of {total} final rows changed; every change is a repaired finding. Unchanged "
               "limitations: everything listed as untested in REPORT.md, apart from the four repaired defects.")


if __name__ == "__main__":
    saved = socket.socket, socket.create_connection
    socket.socket = socket.create_connection = blocked
    try:
        out = []
        with redirect_stdout(io.StringIO()):
            part0(out)
        part1(out)
        part2(out)
        out.append("\nSynthetic only: no collection, no source selected, no issuer adjudicated, no reviewer substituted.")
    finally:
        socket.socket, socket.create_connection = saved
    sys.stdout.write("\n".join(out) + "\n")
