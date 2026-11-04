"""Checks for prereg.py (preparation only; network blocked). Reads the recorded census and s0b3 manifest metadata and
hashes local raw files; parses no response body (instrumented below). Writes only to temporary paths.

Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/prereg_checks.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import netblock  # noqa: E402

import hashlib  # noqa: E402
import json  # noqa: E402
import shutil  # noqa: E402
import tempfile  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
import prereg as P  # noqa: E402

BODY_SHAS = set()


class Checker:
    def __init__(self):
        self.n, self.failures = 0, []

    def eq(self, name, actual, expected):
        self.n += 1
        if actual != expected:
            self.failures.append(f"{name}: got {actual!r}, expected {expected!r}")


class BodyParsed(RuntimeError):
    pass


def guarded_json(orig):
    """json.loads that refuses any input whose bytes are a reuse body (proof that no body is parsed)."""
    def loads(s, *a, **k):
        b = s if isinstance(s, (bytes, bytearray)) else str(s).encode()
        if hashlib.sha256(b).hexdigest() in BODY_SHAS:
            raise BodyParsed("a reuse response body was passed to json.loads")
        return orig(s, *a, **k)
    return loads


def suite(ck, mutant=None):
    m = mutant or {}
    with open(os.path.join(P.REPO, P.SOURCES["s0b3_manifest"][0]), "rb") as f:
        manifest = json.loads(f.read())
    BODY_SHAS.clear()
    BODY_SHAS.update(e["sha256"] for e in manifest["entries"] if e.get("sha256"))
    orig_loads = P.json.loads
    P.json.loads = guarded_json(orig_loads)
    import harness_r3 as H3
    orig_h3 = H3.json.loads
    H3.json.loads = guarded_json(orig_h3)
    undo = []
    for name, fn in m.items():
        undo.append((name, getattr(P, name)))
        setattr(P, name, fn(getattr(P, name)))
    tmp = tempfile.mkdtemp(prefix="tmp_prereg_", dir=HERE)
    saved = (P.CANDIDATE, P.VERIFICATION_JSON, P.VERIFICATION_MD)
    P.CANDIDATE, P.VERIFICATION_JSON, P.VERIFICATION_MD = (os.path.join(tmp, n) for n in
                                                           ("c.json", "v.json", "v.md"))
    try:
        try:
            cand, ver = P.build()
            cand2, ver2 = P.build()
        except BodyParsed as e:
            ck.eq("P1 no response body is parsed during the build", str(e), "no body parsed")
            return
        ck.eq("P1 no response body is parsed during the build", "no body parsed", "no body parsed")
        ck.eq("P2 deterministic", (P.dump(cand) == P.dump(cand2), P.dump(ver) == P.dump(ver2)), (True, True))
        ck.eq("P13 the recorded sources are the frozen ones (no build problem)", cand["build_problems"], [])
        ck.eq("P3 marked as authorizing no run", (cand["authorizes_run"], "AUTHORIZES NO RUN" in cand["status"],
                                                   cand["decisions"]["pending"]), (False, True, ["D7", "D10"]))
        q2 = json.loads(open(os.path.join(P.REPO, P.SOURCES["q2_preregistration"][0]), "rb").read())["issuers"]
        ck.eq("P4 census order and CIKs equal the recorded source",
              ([(c["case"], c["cik"]) for c in cand["census"]["cases"]], cand["census"]["source_sha256"]),
              ([(k, q2[k]) for k in P.CENSUS_ORDER], "43369aa7d8e55eadfb237f786526632f5fe60224025fd04d8e9985d459cf13c2"))
        flat = [e for c in cand["census"]["cases"] for es in c["reuse"].values() for e in es]
        ck.eq("P5 every intended reuse entry is an exact manifest entry; none invented",
              (all(e in manifest["entries"] for e in flat), len(flat), len({e["url"] for e in flat})), (True, 84, 84))
        ck.eq("P6 configuration equals the approved D6 values",
              cand["configuration"], {k: (list(v) if isinstance(v, tuple) else v) for k, v in H3.D6_CONFIG.items()})
        ck.eq("P7 inventory: statuses and agreement with the harness verifier",
              (ver["counts"], ver["disagreements_with_harness_verifier"], ver["manifest_sha256_matches"]),
              ({"VERIFIED": 78, "VERIFIED_NO_BODY": 6}, [], True))
        own = hashlib.sha256(P.dump(cand)).hexdigest()
        ck.eq("P8 no self-hash: the candidate does not contain its own sha256", own in P.dump(cand).decode(), False)
        ck.eq("P9 census E, D7 and D10 left unresolved; fresh pages settled by D5 (owner questions, 2026-11-03)",
              (cand["census_E"]["status"], sorted(k for k in ("Q-CE", "Q-FP", "Q-UA", "D10") if k in cand["unresolved"]),
               cand["owner_questions"]["Q-FP"].startswith("SETTLED by D5")),
              ("UNRESOLVED", ["D10", "Q-CE", "Q-UA"], True))
        # P10 create-only outputs, and change detection
        results = {os.path.basename(p): P.write_create_or_verify(p, d) for p, d in
                   ((P.CANDIDATE, P.dump(cand)), (P.VERIFICATION_JSON, P.dump(ver)))}
        again = {os.path.basename(p): P.write_create_or_verify(p, d) for p, d in
                 ((P.CANDIDATE, P.dump(cand)), (P.VERIFICATION_JSON, P.dump(ver)))}
        with open(P.CANDIDATE, "rb") as f:
            before = f.read()
        differs = P.write_create_or_verify(P.CANDIDATE, P.dump(dict(cand, T="2027-01-01T00:00:00+00:00")))
        with open(P.CANDIDATE, "rb") as f:
            after = f.read()
        ck.eq("P10 outputs are create-only: identical verified, differing refused and left unchanged",
              (results, again, differs, before == after),
              ({"c.json": "WRITTEN", "v.json": "WRITTEN"}, {"c.json": "IDENTICAL", "v.json": "IDENTICAL"}, "DIFFERS",
               True))
        ck.eq("P11 verify: unchanged inputs give no differences", P.verify(), [])
        orig_sha = P.sha_path
        P.sha_path = lambda rel: ("0" * 64 if rel.endswith("transport.py") else orig_sha(rel))
        code_diff = P.verify()
        P.sha_path = orig_sha
        orig_cfg = dict(H3.D6_CONFIG)
        H3.D6_CONFIG["per_case_requests"] = 36
        cfg_diff = P.verify()
        H3.D6_CONFIG.clear()
        H3.D6_CONFIG.update(orig_cfg)
        orig_ve = P.verify_entry
        P.verify_entry = lambda e: ("HASH_MISMATCH", None) if e["url"].endswith("CIK0000320193.json") else orig_ve(e)
        inv_diff = P.verify()
        P.verify_entry = orig_ve
        ck.eq("P11 verify detects a changed code pin, configuration and reuse input",
              ("CHANGED c.json: code_pins" in code_diff, "CHANGED c.json: configuration" in cfg_diff,
               "CHANGED v.json: entries" in inv_diff and "CHANGED v.json: counts" in inv_diff), (True, True, True))
        ck.eq("P12 network entry points blocked", [b for _, b in netblock.proof()], [True] * 4)
        # P14 (2026-11-02) execution freeze tooling: the candidate embedded unchanged; refusals write nothing
        import contextlib
        import io
        with open(P.CANDIDATE, "rb") as f:
            cbytes = f.read()
        ua = "Synthetic Freeze Check synthetic-contact@invalid.test"
        fz = P.make_freeze(cbytes, "RUN-TEST", ua)
        try:
            P.make_freeze(cbytes.replace(b"\n", b"\n "), "RUN-TEST", ua)
            noncanon = "ACCEPTED"
        except ValueError:
            noncanon = "REFUSED"
        ck.eq("P14 a freeze embeds the candidate unchanged, names its sha256, and authorizes nothing",
              (fz["candidate"] == json.loads(cbytes), fz["candidate_sha256"] == hashlib.sha256(cbytes).hexdigest(),
               fz["authorizes_run"], fz["synthetic"], "AUTHORIZES NOTHING" in fz["status"], noncanon),
              (True, True, False, False, True, "REFUSED"))

        def cli(ua_text, out, verify=None, round11=None):
            """P14 runs with the round-11 refusals stubbed (P15 checks them): this candidate is a temporary file, and
            the live-execution flag follows its committed state. `round11` replaces freeze_refusals when given."""
            uaf = os.path.join(tmp, "ua.txt")
            with open(uaf, "w") as f:
                f.write(ua_text)
            saved_verify, saved_r11 = P.verify, P.freeze_refusals
            if verify is not None:
                P.verify = verify
            P.freeze_refusals = round11 or (lambda cand, ua: [])
            buf = io.StringIO()
            try:
                with contextlib.redirect_stdout(buf):
                    rc = P.main(["prereg.py", "freeze", "--run-id", "RUN-TEST", "--user-agent-file", uaf, "--out", out])
            finally:
                P.verify, P.freeze_refusals = saved_verify, saved_r11
            return rc, json.loads(buf.getvalue().strip().splitlines()[-1]), os.path.exists(out)
        out = os.path.join(tmp, "freeze.json")
        got = [cli("investment-engine-research contact@example.com", out)[0::2],
               cli(ua, out, verify=lambda: ["CHANGED c.json: code_pins"])[0::2]]
        rc, res, made = cli(ua, out)
        written = open(out, "rb").read() if made else b""
        ck.eq("P14 freeze CLI: placeholder User-Agent and a stale candidate refused without writing; otherwise "
              "create-only and equal to make_freeze", (got, rc, made, written == P.dump(fz),
                                                       res.get("sha256") == hashlib.sha256(written).hexdigest()),
              ([(3, False), (3, False)], 0, True, True, True))
        # P15 (2026-11-03, round 11) what freeze refuses: SR11-4 a contact with no e-mail address or at a reserved
        # domain; SR11-2 code without live execution (both flag states forced); SR11-3 pinned files not committed
        contacts = ["Synthetic Freeze Check", "Synthetic Freeze Check synthetic-contact@invalid.test",
                    "Synthetic Freeze Check s@mail.example.com", "Synthetic Freeze Check s@EXAMPLE.ORG",
                    "Synthetic Freeze Check s@host.local", "Synthetic Freeze Check s@host.nonexistent-tld"]
        ck.eq("P15 SR11-4 a contact needs an e-mail address at a domain not reserved for documentation or testing",
              [P.contact_problems(u) for u in contacts],
              [["USER_AGENT_NO_EMAIL_ADDRESS"], ["USER_AGENT_RESERVED_DOMAIN invalid.test"],
               ["USER_AGENT_RESERVED_DOMAIN mail.example.com"], ["USER_AGENT_RESERVED_DOMAIN example.org"],
               ["USER_AGENT_RESERVED_DOMAIN host.local"], []])
        import transport as TR
        flag0 = TR.LIVE_EXECUTION_AVAILABLE
        forced = []
        try:
            for state in (False, True):
                TR.LIVE_EXECUTION_AVAILABLE = state
                forced.append("LIVE_EXECUTION_UNAVAILABLE_IN_CODE" in P.freeze_refusals({}, contacts[-1]))
        finally:
            TR.LIVE_EXECUTION_AVAILABLE = flag0
        ck.eq("P15 SR11-2 freeze refuses code without live execution (flag forced False, then True; restored)",
              (forced, TR.LIVE_EXECUTION_AVAILABLE == flag0), ([True, False], True))
        import subprocess
        outside = tempfile.mkdtemp(prefix="prereg_p15_")                # outside the repository
        g, nogit = os.path.join(outside, "git"), os.path.join(outside, "nogit")
        os.makedirs(g)
        os.makedirs(nogit)
        def git(*a):
            return subprocess.run(["git", "-C", g] + list(a), capture_output=True, text=True, check=True)
        git("init", "-q")
        for n, text in (("clean.py", "x = 1\n"), ("changed.py", "x = 1\n"), ("staged.py", "x = 1\n"),
                        (".gitignore", "*.pyc\n")):
            with open(os.path.join(g, n), "w") as f:
                f.write(text)
        git("add", "-A")
        git("-c", "user.name=Prereg Check", "-c", "user.email=prereg-check@invalid.test", "commit", "-q", "-m", "P15")
        for n, text in (("changed.py", "x = 2\n"), ("staged.py", "x = 2\n"), ("new.py", "x = 1\n"),
                        ("ignored.pyc", "")):
            with open(os.path.join(g, n), "w") as f:
                f.write(text)
        git("add", "staged.py")
        names = ["changed.py", "clean.py", "ignored.pyc", "new.py", "staged.py"]
        cand_now = json.loads(P.dump(cand))
        ck.eq("P15 SR11-3 pinned files changed (staged or not), untracked or ignored are not committed; the paths "
              "cover code and input pins, the candidate and its verification; outside git, the state is unknown",
              (P.uncommitted(names, g), P.uncommitted(names, nogit),
               set(P.pinned_paths(cand_now)) >= set(cand_now["code_pins"]) | set(cand_now["input_pins"]) |
               {os.path.relpath(x, P.REPO) for x in (P.CANDIDATE, P.VERIFICATION_JSON, P.VERIFICATION_MD)}),
              ([f"PINNED_FILE_NOT_COMMITTED {n}" for n in ("changed.py", "ignored.pyc", "new.py", "staged.py")],
               ["GIT_STATE_UNKNOWN"], True))
        shutil.rmtree(outside, ignore_errors=True)
        out2 = os.path.join(tmp, "freeze_refused.json")
        rc, res, made = cli(ua, out2, round11=P.freeze_refusals)
        ck.eq("P15 the freeze CLI applies these refusals before writing anything (here: the temporary candidate is not "
              "committed, and the test contact is at a reserved domain)",
              (rc, made, "USER_AGENT_RESERVED_DOMAIN invalid.test" in res.get("refused", []),
               any(r.startswith("PINNED_FILE_NOT_COMMITTED") for r in res.get("refused", []))), (3, False, True, True))
    finally:
        P.CANDIDATE, P.VERIFICATION_JSON, P.VERIFICATION_MD = saved
        P.json.loads = orig_loads
        H3.json.loads = orig_h3
        for name, orig in undo:
            setattr(P, name, orig)
        shutil.rmtree(tmp, ignore_errors=True)


def parse_bodies(orig):
    def verify_entry(e):
        r = orig(e)
        if e.get("local_path") and e.get("sha256"):
            with open(os.path.join(P.REPO, e["local_path"]), "rb") as f:
                P.json.loads(f.read())                      # what the build must never do
        return r
    return verify_entry


def other_vintage(orig):
    q2_manifest = "diagnostics/q2_share_count_study/retrieval_manifest.json"
    return lambda rel: orig(rel) if rel != P.SOURCES["s0b3_manifest"][0] else orig(q2_manifest)


CONTROLS = [
    ("NP1 a reuse body parsed during the build", {"verify_entry": parse_bodies}, ["P1"]),
    ("NP4 any contact accepted (SR11-4 reverted)", {"contact_problems": lambda o: lambda ua: []}, ["P15 SR11-4"]),
    ("NP5 the live-execution flag not checked (SR11-2 reverted)", {"live_execution_available": lambda o: lambda: True},
     ["P15 SR11-2"]),
    ("NP6 commit state not checked (SR11-3 reverted)", {"uncommitted": lambda o: lambda paths, repo=None: []},
     ["P15 SR11-3"]),
    ("NP2 another vintage substituted for the frozen s0b3 manifest", {"sha_path": other_vintage}, ["P13"]),
    ("NP3 outputs overwritten instead of create-only",
     {"write_create_or_verify": lambda o: lambda p, d: (open(p, "wb").write(d), "WRITTEN")[1]}, ["P10"]),
]


def main():
    ck = Checker()
    suite(ck)
    lines, ok = [], True
    for label, mut, intended in CONTROLS:
        c2, exc = Checker(), None
        try:
            suite(c2, mut)
        except Exception as e:
            exc = f"{type(e).__name__}: {e}"
        hits = [f for f in c2.failures if any(f.startswith(p) for p in intended)]
        good = exc is None and bool(hits)
        ok = ok and good
        lines.append(f"  {label}: {'caught on its intended check' if good else 'NOT CAUGHT AS INTENDED'} "
                     f"({len(hits)} intended, {len(c2.failures) - len(hits)} other; "
                     f"{'exception ' + exc[:90] if exc else 'no exception'})")
    ck.eq("no temporary path left behind", [d for d in os.listdir(HERE) if d.startswith("tmp_prereg_")], [])
    out = ["Preregistration tooling checks (recorded metadata and file hashes only; no body parsed; network blocked).", "",
           f"Expectations checked: {ck.n}; not holding: {len(ck.failures)}"]
    out += [f"  NOT HOLDING {x}" for x in ck.failures]
    out += ["Negative controls:"] + lines
    good = ok and not ck.failures
    out += ["", "All expectations hold and every negative control is caught as intended." if good else "CHECKS DO NOT HOLD."]
    sys.stdout.write("\n".join(out) + "\n")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
