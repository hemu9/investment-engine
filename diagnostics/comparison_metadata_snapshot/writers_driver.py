"""Fresh-process driver for the writer checks (synthetic only; network blocked).

Renders one frozen test root and writes its artifact set, optionally killed at an injected point
(writers.FAULT) or with one negative-control mutant. Prints one JSON result. Exit codes: 0 wrote or verified,
3 refused, 77 injected crash.
"""
import argparse
import json
import os
import socket
import sys
import urllib.request


def _blocked(*a, **k):
    raise RuntimeError("network access is blocked in this offline driver")


socket.socket = socket.create_connection = socket.getaddrinfo = _blocked
urllib.request.urlopen = _blocked

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import slice_fixtures_r2  # noqa: E402,F401  (imported first so `fixtures` resolves to this directory)
import writers as W  # noqa: E402


def reuse_input(root):
    p = os.path.join(root, "reuse", "reuse_input.json")
    if not os.path.isfile(p):
        return None
    with open(p) as f:
        ri = json.load(f)
    return {"manifest_path": os.path.join(root, ri["manifest_rel"]), "manifest_sha256": ri["manifest_sha256"],
            "entries": ri["entries"], "root": os.path.join(root, ri["reuse_root_rel"])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--fault", default=None)
    ap.add_argument("--mutant", default=None)
    a = ap.parse_args()
    if a.mutant == "marker_first":
        W.write_sequence = lambda names: [names[-1]] + list(names[:-1])
    elif a.mutant:
        raise SystemExit(f"unknown mutant {a.mutant}")
    rendered = W.render(a.root, reuse_input(a.root))
    W.FAULT = a.fault
    res = W.write_artifacts(a.root, rendered)
    print(json.dumps(res, sort_keys=True))
    return 3 if res["status"] == "REFUSED" else 0


if __name__ == "__main__":
    sys.exit(main())
