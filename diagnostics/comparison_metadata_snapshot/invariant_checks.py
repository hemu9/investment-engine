"""Deterministic generated invariant checks across the whole pipeline (synthetic only; fresh processes; network blocked).

Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/invariant_checks.py
  INV-A restart schedules: clean stops every k requests give the uninterrupted run's results (k = 7, 31, 60).
  INV-B delivery mixes: delivering a deterministic subset of items by verified reuse instead of the transport does not
        change any case's rendered report section (cases whose budgets do not depend on requests).
  INV-C crash sweep: a process death at each of several attempt positions, by three failure kinds, then a new session:
        no dispatch; recorded bytes an unchanged prefix; no request permitted; every case section equals the
        completed run's or carries the unfinished-work warning; no fact row that the completed run lacks.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import netblock  # noqa: E402,F401

import hashlib  # noqa: E402
import json  # noqa: E402
import shutil  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
import integration_checks as IC  # noqa: E402
import slice_fixtures_r2 as FX2  # noqa: E402
import synthetic_chain as CAMP  # noqa: E402  (2026-11-02: the freeze chain)

MIX_CASES = ("SYN01", "SYN05", "SYN06", "SYN07", "SYN12", "SYN13")


def strip_source(fact):
    return {k: v for k, v in fact.items() if k != "source"}


def case_sections(out):
    return IC.sections(out["report.md"].decode())


def run_root(extra_reuse=None, stop_every=None):
    root = IC.tmp()
    prereg, script = CAMP.build(root, extra_reuse=extra_reuse)
    statuses = IC.sessions(root, prereg, script, stop_every=stop_every, limit=200)
    IC.pipe("render", "--root", root, "--prereg", prereg)
    return root, prereg, script, statuses, IC.read_out(root)


def mix(seed, requested):
    """A deterministic subset of the mixable cases' fresh URLs that the uninterrupted run requested, chosen by
    hashing (url, seed)."""
    picked = {}
    for c, specs, reuse, over in CAMP.main_cases():
        if c["name"] not in MIX_CASES:
            continue
        for url, seq in specs.items():
            if url in reuse or url in over or url not in requested or not (
                    seq and isinstance(seq[0], tuple) and seq[0][0] == "ok"):
                continue
            if int(hashlib.sha256(f"{seed}|{url}".encode()).hexdigest(), 16) % 2 == 0:
                picked[url] = "body"
    return picked


def main():
    ck = IC.Checker()
    base_root, _, _, st, base = run_root()
    ck.eq("BASE uninterrupted run completes", st, [(0, "COMPLETED")])
    base_secs, base_facts = case_sections(base), [json.loads(x) for x in base["facts.jsonl"].decode().splitlines()]
    base_man = json.loads(base["manifest.json"])
    lines = []
    for k in (7, 31, 60):                                    # INV-A
        root, _, _, statuses, out = run_root(stop_every=k)
        man = json.loads(out["manifest.json"])
        ck.eq(f"INV-A stops every {k}: case sections, facts and normalized manifest equal the uninterrupted run",
              (case_sections(out) == base_secs,
               [IC.WC.strip_sessions(json.loads(x)) for x in out["facts.jsonl"].decode().splitlines()] ==
               [IC.WC.strip_sessions(f) for f in base_facts],
               IC.normalized(man["cases"]) == IC.normalized(base_man["cases"]), statuses[-1]),
              (True, True, True, (0, "COMPLETED")))
        lines.append(f"  INV-A stop every {k:2}: {len(statuses)} sessions")
        shutil.rmtree(root, ignore_errors=True)
    requested = {r["url"] for r in IC.ledger(base_root)[0] if r["type"] == "attempt_start"}
    for seed in (1, 2):                                      # INV-B
        picked = mix(seed, requested)
        root, _, _, statuses, out = run_root(extra_reuse=picked)
        secs = case_sections(out)
        man = json.loads(out["manifest.json"])
        reused = sorted({i["url"] for c in man["cases"] for i in c["items"] if i["origin"] == "reused"} & set(picked))
        ck.eq(f"INV-B mix {seed}: {len(picked)} items reused instead of fetched; case sections unchanged",
              (reused == sorted(picked), {c: secs.get(c) == base_secs.get(c) for c in MIX_CASES},
               [strip_source(f) for f in (json.loads(x) for x in out["facts.jsonl"].decode().splitlines())] ==
               [strip_source(f) for f in base_facts]),
              (True, {c: True for c in MIX_CASES}, True))
        lines.append(f"  INV-B mix {seed}: {len(picked)} items delivered by reuse")
        shutil.rmtree(root, ignore_errors=True)
    total = len([r for r in IC.ledger(base_root)[0] if r["type"] == "attempt_start"])
    bodies = len([r for r in IC.ledger(base_root)[0] if r["type"] == "attempt_end" and r["outcome"] == "ok"])
    positions = {"ledger:before:attempt_start": (5, 40, 80, 120), "ledger:after:attempt_end": (5, 40, 80, 120),
                 "store:partial": tuple(max(1, bodies * f // 4) for f in (1, 2, 3)) + (bodies,)}  # within the body count
    for kind in ("ledger:before:attempt_start", "store:partial", "ledger:after:attempt_end"):   # INV-C
        for k in positions[kind]:
            root = IC.tmp()
            prereg, script = CAMP.build(root)
            rc, _ = IC.pipe("run", "--root", root, "--prereg", prereg, "--session", "S1", "--synthetic", script,
                            "--storage-fault", f"{kind}:{k}")
            recs1, _, b1 = IC.ledger(root)
            rc2, res2 = IC.pipe("run", "--root", root, "--prereg", prereg, "--session", "S2", "--t0", 100000,
                                "--synthetic", script)
            recs2, problems, b2 = IC.ledger(root)
            IC.pipe("render", "--root", root, "--prereg", prereg)
            out = IC.read_out(root)
            man = json.loads(out["manifest.json"]) if "manifest.json" in out else {}
            secs = case_sections(out) if "report.md" in out else {}
            flagged_or_equal = {c: (secs.get(c) == base_secs.get(c)) or ("RUN INCOMPLETE FOR THIS CASE" in (secs.get(c) or ""))
                                for c in IC.ORDER}
            facts = [strip_source(json.loads(x)) for x in out.get("facts.jsonl", b"").decode().splitlines()]
            base_rows = [strip_source(f) for f in base_facts]
            ck.eq(f"INV-C {kind}:{k}: killed; new session dispatches nothing; prefix kept; fail-closed; every case equal "
                  f"or flagged; no extra fact rows",
                  (rc, rc2, (res2 or {}).get("session_requests"), b2[:len(b1)] == b1, problems,
                   (man.get("accounting") or {}).get("permits_requests"), (man.get("run_completeness") or {}).get("status"),
                   all(flagged_or_equal.values()), all(f in base_rows for f in facts)),
                  (77, 0, 0, True, [], False, "INCOMPLETE_RUN", True, True))
            if k == 120 and kind == "ledger:after:attempt_end":
                rev11 = next((i for c in man.get("cases", []) if c["case"] == "SYN11" for i in c["items"]
                              if i.get("concept") == "us-gaap:Revenues"), {})
                ck.eq("INV-C SYN11 keeps its governing LIMIT after recovery (section equals the completed run's)",
                      (rev11.get("state"), secs.get("SYN11") == base_secs.get("SYN11")),
                      ("LIMIT: PER_CASE_REQUESTS", True))
            lines.append(f"  INV-C {kind}:{k:3}: S1 attempts {len(IC.starts(recs1))}, flagged cases "
                         f"{sum(1 for c in IC.ORDER if 'RUN INCOMPLETE FOR THIS CASE' in (secs.get(c) or ''))}, "
                         f"fact rows {len(facts)}/{len(base_rows)}")
            shutil.rmtree(root, ignore_errors=True)
    controls = []                                            # each repair reverted: INV-C at one crash point must fail
    for label, mutant in (("NINV1 last recorded stop shown, limits not preferred (fe2630c rule)", "last_stop_rule"),
                          ("NINV2 items stopped by unknown accounting not counted as unfinished", "stopped_not_unfinished")):
        root = IC.tmp()
        prereg, script = CAMP.build(root)
        IC.pipe("run", "--root", root, "--prereg", prereg, "--session", "S1", "--synthetic", script, "--storage-fault",
                "ledger:after:attempt_end:120")
        IC.pipe("run", "--root", root, "--prereg", prereg, "--session", "S2", "--t0", 100000, "--synthetic", script)
        IC.pipe("render", "--root", root, "--prereg", prereg, mutant=mutant)
        secs = case_sections(IC.read_out(root))
        bad = [c for c in IC.ORDER if secs.get(c) != base_secs.get(c) and "RUN INCOMPLETE FOR THIS CASE" not in
               (secs.get(c) or "")]
        if mutant == "last_stop_rule":                       # judged on its own assertion (the flag masks it in INV-C)
            bad = [] if secs.get("SYN11") == base_secs.get("SYN11") else ["SYN11 section differs (LIMIT lost)"]
        controls.append(f"  {label}: {'caught: INV-C fails' if bad else 'NOT CAUGHT'} (unflagged differing cases {bad})")
        ck.eq(f"{label} is caught by INV-C", bool(bad), True)
        shutil.rmtree(root, ignore_errors=True)
    for d in os.listdir(HERE):
        if d.startswith("tmp_integration_"):
            shutil.rmtree(os.path.join(HERE, d), ignore_errors=True)
    lines += ["", "Negative controls:"] + controls
    out = ["Generated invariant checks (synthetic 13-case campaign; fresh pipeline.py processes; network blocked).",
           f"Uninterrupted run: {total} requests.", ""] + lines + ["",
           f"Expectations checked: {ck.n}; not holding: {len(ck.failures)}"]
    out += [f"  NOT HOLDING {x}" for x in ck.failures]
    good = not ck.failures
    out += ["", "Generated from fixed seeds and positions; they sample the space and prove nothing beyond the cases run.",
            "All invariants hold on the generated cases." if good else "INVARIANTS DO NOT HOLD."]
    sys.stdout.write("\n".join(out) + "\n")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
