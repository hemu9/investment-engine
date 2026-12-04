"""Synthetic inputs through the document chain a real run uses (2026-11-02; unmistakably synthetic).

synthetic_campaign.py (unchanged since dec43ae; the earlier reproductions still use its legacy output) builds the
synthetic cases, reuse inputs and scripted responses. build() here runs it, then replaces its legacy
synthetic_prereg.json with the chain the operator entry point now requires:
  synthetic_candidate.json      "synthetic": true, "authorizes_run": false; pins the code that runs (the operator entry
                                point's module closure and this directory's tooling), the runtime and the synthetic
                                reuse manifest
  synthetic_freeze.json         built from it by prereg.make_freeze, with the synthetic test User-Agent
  synthetic_authorization.json  a SYNTHETIC TEST authorization record naming the freeze's sha256 (not an owner decision)
and adds to script.json optional timing doubles (sleep overshoot, ledger and storage delays) and script overrides.
Extra kind: agg_bytes_full, the approved 200 MB aggregate-byte threshold at full scale with generated bodies.
"""
import base64
import hashlib
import json
import os

import synthetic_campaign as SC
import pins as PN
import prereg as P

FX2, H3, L, F, FY25, LAT, UA = SC.FX2, SC.H3, SC.L, SC.F, SC.FY25, SC.LAT, SC.UA
main_cases, enc = SC.main_cases, SC.enc
_CLOSURE = {}


def gen_page(cik, i, size):
    """synthetic_campaign.big_page's bytes as a generator spec: prefix + "x" * size + suffix, made when served."""
    cols = FX2.cols([L(f"{cik}-F{i:03d}", f"2026-09-{30 - i:02d}", form="8-K")])
    cols["synthetic_padding"] = "@@PAD@@"
    pre, suf = json.dumps(cols).split("@@PAD@@")
    return {"prefix": base64.b64encode(pre.encode()).decode(), "fill": "x", "size": size,
            "suffix": base64.b64encode(suf.encode()).decode()}


def agg_bytes_full_cases():
    """13 cases x 5 generated archive pages of 4,000,000 padding bytes. Each case stops at its 15 MB threshold after 4
    pages (about 16 MB: the in-flight overshoot); after 12 cases about 192 MB are known, so case 13 crosses the approved
    200 MB aggregate threshold on its second page and its third page is LIMIT: AGGREGATE_BYTES."""
    out = []
    for n in range(13):
        cik = 9401 + n
        d = [{"name": FX2.pname(cik, i), "filingCount": 1, "filingFrom": f"2026-09-{30 - i:02d}",
              "filingTo": f"2026-09-{30 - i:02d}"} for i in range(1, 6)]
        p = {FX2.purl(FX2.pname(cik, i)): [("ok", b"{}")] for i in range(1, 6)}
        c, s = FX2.case(f"FUL{n + 1:02d}", cik, [L(f"{cik}-A1", "2026-02-10")], d, p,
                        rev=[F(*FY25, 1, f"{cik}-A1", "2026-02-10")], rfc=None)
        over = {FX2.purl(FX2.pname(cik, i)): [["ok", {"gen": gen_page(cik, i, 4_000_000)}, {}, LAT]] for i in range(1, 6)}
        out.append((c, s, {}, over))
    return out


EXTRA_KINDS = {"agg_bytes_full": agg_bytes_full_cases}


def legacy_build(root, kind, extra_reuse):
    if kind in SC.CONFIG:
        return SC.build(root, kind, extra_reuse)
    saved_cases, saved_config = SC.budget_cases, dict(SC.CONFIG)
    SC.budget_cases, SC.CONFIG[kind] = (lambda k: EXTRA_KINDS[k]()), {}
    try:
        return SC.build(root, kind, extra_reuse)
    finally:
        SC.budget_cases = saved_cases
        SC.CONFIG.clear()
        SC.CONFIG.update(saved_config)


def code_pins():
    """The module closure of the operator entry point (measured once per process) plus this directory's tooling."""
    if "closure" not in _CLOSURE:
        _CLOSURE["closure"] = P.module_closure()
    return dict(_CLOSURE["closure"], **P.slice_directory_pins())


def authorization_record(freeze_bytes, run_id, authorization_id="AUTH-SYNTHETIC-CAMPAIGN"):
    return {"artifact": "collection_authorization", "decision": "D10", "synthetic": True,
            "authorization_id": authorization_id, "run_id": run_id,
            "execution_freeze_sha256": hashlib.sha256(freeze_bytes).hexdigest(),
            "note": "SYNTHETIC TEST RECORD written by synthetic_chain.py. Not an owner decision; authorizes nothing real."}


def write(path, data):
    with open(path, "wb") as f:
        f.write(data)


def build(root, kind="main", extra_reuse=None, timing=None, script_over=None, config=None):
    """-> (freeze path, script path). timing: script.json timing doubles. script_over: {url: [behaviour tuples]}
    replacing scripted ones (bodies as bytes). config: configuration overrides (synthetic only)."""
    legacy, script_path = legacy_build(root, kind, extra_reuse)
    with open(legacy, "rb") as f:
        lp = json.loads(f.read())
    os.remove(legacy)                                  # the new entry point accepts only the chain below
    with open(os.path.join(root, lp["reuse_source"]["manifest"]), "rb") as f:
        man_sha = hashlib.sha256(f.read()).hexdigest()
    cand = {"artifact": "synthetic_candidate", "synthetic": True, "authorizes_run": False,
            "status": "SYNTHETIC TEST INPUT ONLY", "T": lp["T"], "configuration": dict(lp["configuration"], **(config or {})),
            "census": lp["census"], "census_E": lp["census_E"], "reuse_source": lp["reuse_source"],
            "code_pins": code_pins(), "runtime": PN.runtime(),
            "input_pins": {lp["reuse_source"]["manifest"]: man_sha}, "input_pin_base": "RUN_ROOT"}
    cand_bytes = P.dump(cand)
    write(os.path.join(root, "synthetic_candidate.json"), cand_bytes)
    freeze_bytes = P.dump(P.make_freeze(cand_bytes, lp["run_id"], UA))
    write(os.path.join(root, "synthetic_freeze.json"), freeze_bytes)
    write(os.path.join(root, "synthetic_authorization.json"), P.dump(authorization_record(freeze_bytes, lp["run_id"])))
    if timing or script_over:
        with open(script_path, "rb") as f:
            sj = json.loads(f.read())
        for url, seq in (script_over or {}).items():
            sj["script"][url] = [[enc(x) for x in b] for b in seq]
        sj["timing"] = timing or {}
        write(script_path, json.dumps(sj, sort_keys=True).encode())
    return os.path.join(root, "synthetic_freeze.json"), script_path


def auth_path(freeze_path):
    return os.path.join(os.path.dirname(freeze_path), "synthetic_authorization.json")
