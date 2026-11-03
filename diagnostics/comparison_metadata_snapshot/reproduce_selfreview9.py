"""Self-review reproduction, round 9 (2026-11-03, against b32fcc7). Synthetic only; network blocked.

Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/reproduce_selfreview9.py
The code as committed at b32fcc7 runs from a temporary git worktree (removed afterwards). The real candidate's reuse
bodies live under the git-ignored data/ directory, which a worktree lacks, so both items use a real-shaped TEST
candidate built from the synthetic chain (as acceptance check AC8 does), with the candidate deriver and approved root
injected through pipeline.LIVE_ENVIRONMENT. Nothing is sent: the network stays blocked, and live execution is
unavailable in code.

  SR9-1 the runbook requires `python3 -I`, but nothing enforces it. In a process started without -I and with
        PYTHONPATH naming a directory that holds stringprep.py, every point-of-use check of a real-shaped candidate
        passes (the directory is outside the repository, so SR7-5's check does not see it), and the host-name
        encoding a live request performs then imports that file in place of the standard library.
  SR9-2 the runbook's TLS pre-flight (a non-empty trust store; SSL_CERT_FILE and SSL_CERT_DIR unset) is procedure
        only. With both variables naming empty locations, the trust store holds no CA certificate, yet the verified
        live path proceeds to build the opener (exit 4 only because live execution is unavailable in code). Once
        enabled, every attempt would fail certificate verification as a counted, retried connection failure.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
COMMIT = "b32fcc7"

COMMON = r'''
import builtins, contextlib, io, json, os, ssl, sys
SLICE, TMP = sys.argv[1], sys.argv[2]
sys.path.insert(0, SLICE)
import netblock, synthetic_chain as C, prereg as P, pipeline as PL
root = os.path.join(TMP, "root")
os.makedirs(root)
fz_s, sc = C.build(root)
with open(os.path.join(root, "synthetic_candidate.json"), "rb") as f:
    scand = json.loads(f.read())
cb = P.dump(dict(scand, artifact="candidate_preregistration", synthetic=False,
                 status="TEST CANDIDATE FOR A REPRODUCTION. NOT A REAL CANDIDATE.",
                 configuration=PL.APPROVED_CONFIGURATION, T=PL.H3.T.isoformat()))
fzb = P.dump(P.make_freeze(cb, "RUN-SR9-TEST", "Synthetic Reproduction synthetic-contact@invalid.test"))
fz = os.path.join(root, "test_freeze.json")
with open(fz, "wb") as f:
    f.write(fzb)
auth = os.path.join(root, "test_auth.json")
with open(auth, "wb") as f:
    f.write(P.dump(dict(C.authorization_record(fzb, "RUN-SR9-TEST", "TEST-SR9-NOT-AN-OWNER-DECISION"), synthetic=False)))
PL.LIVE_ENVIRONMENT.update(derive_candidate=lambda: json.loads(cb), approved_root=root)   # io stays the real live_io
def call(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = PL.main([str(a) for a in argv])
    return rc, json.loads(buf.getvalue().strip().splitlines()[-1])
'''

DRIVER_ISOLATION = COMMON + r'''
rc, res = call("prepare", "--root", root, "--prereg", fz, "--authorization-record", auth)
try:
    "data.sec.gov".encode("idna")
    err = None
except Exception as e:
    err = type(e).__name__
print(json.dumps({"isolated": sys.flags.isolated, "prepare": [rc, res.get("refusals_at_this_point")],
                  "loaded_after_check": getattr(builtins, "SR9_PROBE", None), "error": err}))
'''

DRIVER_TLS = COMMON + r'''
stats = ssl.create_default_context().cert_store_stats()
rc, res = call("run", "--root", root, "--prereg", fz, "--authorization-record", auth, "--session", "S1", "--live")
print(json.dumps({"x509_ca": stats["x509_ca"], "env": [bool(os.environ.get("SSL_CERT_FILE")),
                                                         bool(os.environ.get("SSL_CERT_DIR"))],
                  "run": [rc, res.get("refused")], "ledger": os.path.exists(os.path.join(
                      root, "diagnostics", "comparison_metadata_snapshot", "ledger.jsonl"))}))
'''


def drive(code, slice_dir, work, isolated, env_extra):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "SSL_CERT"))}
    env.update(env_extra)
    p = subprocess.run([sys.executable] + (["-I"] if isolated else []) + ["-c", code, slice_dir, work],
                       capture_output=True, text=True, timeout=1800, env=env, cwd=work)
    if not p.stdout.strip():
        raise RuntimeError("DRIVER FAILED\n" + p.stderr[-3000:])
    return json.loads(p.stdout.strip().splitlines()[-1])


def main():
    tmpd = tempfile.mkdtemp(prefix="repro_sr9_")
    wt = os.path.join(tmpd, "wt")
    try:
        subprocess.run(["git", "-C", REPO, "worktree", "add", "-q", "--detach", wt, COMMIT], check=True)
        slice_dir = os.path.join(wt, "diagnostics", "comparison_metadata_snapshot")
        pp = os.path.join(tmpd, "pythonpath")
        os.makedirs(pp)
        with open(os.path.join(pp, "stringprep.py"), "w") as f:
            f.write("import builtins\nbuiltins.SR9_PROBE = __file__\nraise ImportError('SR9 probe: not the standard library')\n")
        empty_dir = os.path.join(tmpd, "empty_certs")
        os.makedirs(empty_dir)
        empty_file = os.path.join(tmpd, "empty_cert.pem")
        open(empty_file, "w").close()
        res = {}
        for key, code, isolated, env in (("isolation", DRIVER_ISOLATION, False, {"PYTHONPATH": pp}),
                                         ("tls", DRIVER_TLS, True, {"SSL_CERT_FILE": empty_file,
                                                                   "SSL_CERT_DIR": empty_dir})):
            work = os.path.join(tmpd, key)
            os.makedirs(work)
            res[key] = drive(code, slice_dir, work, isolated, env)
        iso, tls = res["isolation"], res["tls"]
        loaded = iso["loaded_after_check"] or ""
        items = [
            ("SR9-1 without -I, a PYTHONPATH file named like a standard-library module passes every point-of-use check "
             "and is then imported by a live request's host-name encoding",
             iso["isolated"] == 0 and iso["prepare"] == [0, []] and loaded.startswith(pp),
             f"sys.flags.isolated {iso['isolated']}; prepare {iso['prepare']}; imported afterwards from "
             f"{os.path.relpath(loaded, tmpd) if loaded else None} ({iso['error']})"),
            ("SR9-2 an empty TLS trust store set through SSL_CERT_FILE and SSL_CERT_DIR is not refused: the verified "
             "live path proceeds to build the opener",
             tls["x509_ca"] == 0 and tls["run"][0] == 4 and (tls["run"][1] or [""])[0].startswith(
                 "LIVE_EXECUTION_UNAVAILABLE") and not tls["ledger"],
             f"CA certificates loaded: {tls['x509_ca']}; variables set: {tls['env']}; run exit {tls['run'][0]} "
             f"{(tls['run'][1] or [''])[0][:60]}...; ledger written: {tls['ledger']}"),
        ]
        lines = [f"Self-review reproduction, round 9, against {COMMIT} (temporary worktree). Synthetic only; network "
                 "blocked; nothing sent.", ""]
        for label, ok, obs in items:
            lines += [f"{'REPRODUCED' if ok else 'NOT REPRODUCED'}  {label}", f"    {obs}"]
        lines += ["", f"{sum(ok for _, ok, _ in items)} of {len(items)} reproduced."]
        sys.stdout.write("\n".join(lines) + "\n")
        return 0 if all(ok for _, ok, _ in items) else 1
    finally:
        subprocess.run(["git", "-C", REPO, "worktree", "remove", "--force", wt], capture_output=True)
        shutil.rmtree(tmpd, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
