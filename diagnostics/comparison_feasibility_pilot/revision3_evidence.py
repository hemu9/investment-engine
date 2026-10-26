"""Comparison feasibility pilot, Revision 3 evidence (offline preparation; synthetic only; 2026-10-25 UTC).

Part 0. Pins every Revision 1 and Revision 2 artifact by sha256 and reproduces their recorded outputs.
Part 1. Runs the Revision 3 regression scenarios on the pinned Revision 2 diagnostic and on Revision 3, applying both
        revisions' independent audits to both runs.
Part 2. Re-runs every earlier synthetic scenario (Revision 1's, with its implicit $0 cost declared, and Revision 2's)
        through Revision 3 and lists every changed row against Revision 2.
Run from the repository root:  python3 -I diagnostics/comparison_feasibility_pilot/revision3_evidence.py
"""
import copy
import hashlib
import os
import socket
import subprocess
import sys

HERE = "diagnostics/comparison_feasibility_pilot"
PINNED = {"workflow.py": "bf2266df733d4702daadfd9deee58b60290a389be771bf3ad82fdf48d5dfbd3a",
          "fixtures.py": "391af1d82af68d481f432c7d6415aaaf135b0cc4130b81f3a68deb770d55d95f",
          "output.txt": "bb7a25df16960d4ed72a40f1e3cfe79670e165192ab32a8c2231a9834924e7de",
          "workflow_r2.py": "23144891cad7176d2176672397119e1be3d82c4640bd64ae0d05cda5b564f549",
          "fixtures_r2.py": "cca5a4c86197e62a06a262156587a53c84430ecd60f98a85e12454e50865d602",
          "output_r2.txt": "34940d117592fd3ba3daecdda984e2ae02f6461de31476e9d1ecdae4c178228b",
          "revision2_evidence.py": "12b01fd4003cecb85481b7ae5d96d9d31e3bf57f591941098d7b8f4497d95e94",
          "revision2_evidence.txt": "8320f31d7672f21cd61aca97c549d2bd8ab5095cefcabd384a96204172fe4d5a"}
for name, sha in PINNED.items():
    got = hashlib.sha256(open(os.path.join(HERE, name), "rb").read()).hexdigest()
    assert got == sha, f"historical artifact changed: {name} {got}"
sys.path.insert(0, HERE)
import fixtures as f1             # noqa: E402
import fixtures_r2 as f2          # noqa: E402
import fixtures_r3 as f3          # noqa: E402
import workflow_r2 as r2          # noqa: E402
import workflow_r3 as r3          # noqa: E402

OUTPUTS = {"workflow.py": "output.txt", "workflow_r2.py": "output_r2.txt",
           "revision2_evidence.py": "revision2_evidence.txt"}


def part0(out):
    out.append("Part 0. Revision 1 and Revision 2 artifacts are byte-identical to their pinned hashes; outputs reproduce")
    for name, sha in PINNED.items():
        out.append(f"  {name:24s} sha256 {sha[:16]}... unchanged")
    for script, recorded in OUTPUTS.items():
        got = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, script)], capture_output=True,
                             check=True).stdout
        assert got == open(os.path.join(HERE, recorded), "rb").read(), f"{script} does not reproduce {recorded}"
        out.append(f"  {script} reproduces {recorded}")


def failures(mod, run):
    out = []
    for audit in mod.AUDITS:
        try:
            audit(run)
        except AssertionError as e:
            out.append(f"{audit.__name__}: {e.args[0][0]}")
    return out


def part1(out):
    out.append("\nPart 1. Revision 3 regression scenarios: Revision 2 (pinned) against Revision 3")
    for scen in f3.SCENARIOS:
        out.append(f"  {scen['id']}: {scen['title']}")
        a = r2.Run(copy.deepcopy(scen)).run()
        b = r3.Run(copy.deepcopy(scen)).run()
        r3.check(b)
        for cid, exp in scen["expect"].items():
            for row in sorted(set(exp.get("rows", {})) | set(exp.get("history", {}))):
                out.append(f"    {cid} {row:18s} R2 {' -> '.join(c for _, c, _ in a.state[cid]['rows'][row])}")
                out.append(f"    {'':3s} {'':18s} R3 {' -> '.join(c for _, c, _ in b.state[cid]['rows'][row])}")
        out.append(f"    Revision 2 audits on R2 run: {failures(r2, a) or 'none fail'}")
        out.append(f"    Revision 3 audits on R2 run: {failures(r3, a) or 'none fail'}")
        out.append(f"    Revision 2 audits on R3 run: {failures(r2, b) or 'none fail'}")
        out.append(f"    Revision 3 audits on R3 run: {failures(r3, b) or 'none fail'}; expectations hold")


def part2(out):
    out.append("\nPart 2. Every earlier synthetic scenario through Revision 3, against Revision 2")
    total = changed = 0
    for label, scens in (("Revision 1 scenarios", f1.SCENARIOS), ("Revision 2 scenarios", f2.SCENARIOS)):
        for scen in scens:
            s = copy.deepcopy(scen)
            if label.startswith("Revision 1"):
                s["cost"] = {src: scen["cost"].get(src, 0.0) for src in ("SEC", "CAL", "PRICE")}
            a, b = r2.Run(copy.deepcopy(s)).run(), r3.Run(copy.deepcopy(s)).run()
            assert not failures(r3, b), (scen["id"], failures(r3, b))
            if label.startswith("Revision 2"):
                r3.check(b)                                          # Revision 2's expectations still hold
            same_ledger = [e[:7] for e in a.ledger] == [e[:7] for e in b.ledger]
            rows = []
            for cid in a.state:
                for row in r3.ROWS:
                    total += 1
                    ha = [c for _, c, _ in a.state[cid]["rows"][row]]
                    hb = [c for _, c, _ in b.state[cid]["rows"][row]]
                    if ha != hb:
                        changed += 1
                        rows.append(f"    {cid} {row}: {ha} -> {hb}")
            out.append(f"  {label} {scen['id']}: {len(rows)} changed row histories; ledger "
                       f"{'identical' if same_ledger else 'differs'}; Revision 3 audits hold")
            out += rows
    out.append(f"  {changed} of {total} row histories changed. Revision 2's own regression expectations hold "
               "under Revision 3.")


if __name__ == "__main__":
    saved = socket.socket, socket.create_connection
    out = []
    part0(out)
    socket.socket = socket.create_connection = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("network blocked"))
    try:
        part1(out)
        part2(out)
        out.append("\nSynthetic only: no collection, no source selected, no issuer adjudicated, no reviewer substituted.")
    finally:
        socket.socket, socket.create_connection = saved
    sys.stdout.write("\n".join(out) + "\n")
