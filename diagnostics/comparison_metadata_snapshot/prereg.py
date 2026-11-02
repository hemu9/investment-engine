"""Candidate preregistration and reuse-input verification for the metadata/snapshot slice (preparation only).

Commands (from the repository root, network blocked):
  python3 -I diagnostics/comparison_metadata_snapshot/prereg.py build    writes candidate_preregistration.json and
                                                                       input_verification.{json,md}
  python3 -I diagnostics/comparison_metadata_snapshot/prereg.py verify   re-derives everything and reports changes
  python3 -I diagnostics/comparison_metadata_snapshot/prereg.py hash     prints the candidate's sha256

The candidate is NOT an execution freeze and authorizes no run (D7 and D10 pending). Inputs are read as recorded
metadata only: the census from the Q2 study preregistration, and the reuse entries from the s0b3 fetch manifest.
Local raw files are checked for existence, size and sha256. No response body is parsed or interpreted. Nothing is
substituted, fetched or invented: a missing or mismatched input is reported as such.

Pins and what each covers (no pin covers the candidate file itself; its sha256 is printed by `hash`, for a later
approval record to cite, which avoids self-hashing):
  code_pins   sha256 of the named source file's bytes at build time;
  input_pins  sha256 of the named document or manifest's bytes;
  reuse       each entry is the exact s0b3 manifest entry (every field). Its `sha256` field is the body hash that
              the manifest recorded; verification compares the local file's bytes with it. It does not show when
              the bytes were public: retrieval time is not availability.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import netblock  # noqa: E402,F401
import slice_fixtures_r2  # noqa: E402,F401  (so `fixtures` resolves to this directory before the harness path)
import harness_r3 as H3  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
CANDIDATE = os.path.join(HERE, "candidate_preregistration.json")
VERIFICATION_JSON = os.path.join(HERE, "input_verification.json")
VERIFICATION_MD = os.path.join(HERE, "input_verification.md")

# Stated order (proposal "Census: the order is unchanged"; protocol §2.1). Verified against the recorded source.
CENSUS_ORDER = ("AAPL", "AMGN", "DOW", "HD", "HON", "JNJ", "JPM", "MCD", "MRK", "SMG", "TRV", "UNH", "WMT")
SOURCES = {
    "q2_preregistration": ("diagnostics/q2_share_count_study/preregistration.json",
                           "43369aa7d8e55eadfb237f786526632f5fe60224025fd04d8e9985d459cf13c2"),
    "s0b3_manifest": ("diagnostics/s0b3_restatement_incidence/fetch_manifest.json",
                      "e176e231d8b9cbe33ac56f60c2b14696706e4c54f84e754f2edb6c9d1332b672"),
}
DOCUMENTS = ("docs/COMPARISON_METADATA_SNAPSHOT_SLICE_PROPOSAL.md", "docs/COMPARISON_FEASIBILITY_PILOT_PROTOCOL.md")
CODE = ("diagnostics/comparison_metadata_snapshot/harness_r3.py", "diagnostics/comparison_metadata_snapshot/storage_r2.py",
        "diagnostics/comparison_metadata_snapshot/transport.py", "diagnostics/comparison_metadata_snapshot/writers.py",
        "diagnostics/comparison_metadata_snapshot/pipeline.py", "diagnostics/comparison_metadata_snapshot/prereg.py",
        "diagnostics/comparison_metadata_snapshot/netblock.py",
        "diagnostics/comparison_feasibility_pilot/workflow_r3.py", "src/investment_engine/point_in_time/market_data.py",
        "src/investment_engine/point_in_time/period_identity.py")
REVENUE = ("us-gaap:Revenues", "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax")
UNRESOLVED = {
    "Q-CE": "Census E (disclosure only): no preregistration-metadata source fixes it. Protocol §2.1 says it is "
            "'recorded beside the selected E for comparison only'. Which recorded artifact and field is it?",
    "Q-FP": "Archive pages named by a reused submissions record but absent from the s0b3 set are fetched fresh "
            "(R1). They cannot be enumerated without parsing the record, so they are decided at execution.",
    "Q-UA": "D7: the SEC User-Agent contact. Not supplied. The s0b3 vintage itself was retrieved with the "
            "placeholder User-Agent recorded in its manifest.",
    "Q-RA": "Retry-After: recorded, not obeyed; the approved backoff is 2 s then 4 s.",
    "Q-RD": "Redirects: not followed; a 3xx is a final UNAVAILABLE ('any other HTTP status is final').",
    "Q-TO": "Timeout: read as 30 s total per attempt (connection and reading). A read blocking past it is cut "
            "afterwards; R-TO: harness_r3 counts at most 30 s per attempt, so an overrun on a session's last request "
            "is under-counted (the true elapsed is recorded).",
    "D10": "Collection is not authorized. This candidate authorizes no run.",
}


def sha_path(rel):
    with open(os.path.join(REPO, rel), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def stream_sha(path):
    h, n = hashlib.sha256(), 0
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
            n += len(chunk)
    return h.hexdigest(), n


def load_json(rel):
    with open(os.path.join(REPO, rel), "rb") as f:
        return json.loads(f.read())


def census():
    issuers = load_json(SOURCES["q2_preregistration"][0])["issuers"]
    problems = []
    if tuple(issuers) != CENSUS_ORDER:
        problems.append(f"CENSUS_ORDER_DIFFERS: recorded {list(issuers)}")
    return [{"position": i + 1, "case": c, "cik": issuers.get(c)} for i, c in enumerate(CENSUS_ORDER)], problems


def reuse_entries(manifest, cik):
    pad = f"CIK{cik:010d}"
    out = {"submissions": [], "archive_pages": [], "revenue_concepts": []}
    for e in manifest["entries"]:
        url = e.get("url") or ""
        if e.get("kind") == "submissions" and url.endswith(f"/{pad}.json"):
            out["submissions"].append(e)
        elif e.get("kind") == "submissions_page" and f"/{pad}-submissions-" in url:
            out["archive_pages"].append(e)
        elif e.get("kind") == "companyconcept" and f"/{pad}/" in url and e.get("concept") in REVENUE:
            out["revenue_concepts"].append(e)
    for k in out:
        out[k].sort(key=lambda e: e["url"])
    return out


def verify_entry(e):
    """VERIFIED / VERIFIED_NO_BODY / MISSING_FILE / SIZE_MISMATCH / HASH_MISMATCH / BODY_RECORD_INCOMPLETE /
    PATH_OUTSIDE_REPOSITORY. Reads bytes for hashing only."""
    sha, path, status = e.get("sha256"), e.get("local_path"), e.get("http_status")
    if sha is None and path is None:
        return ("VERIFIED_NO_BODY" if status != 200 else "BODY_RECORD_INCOMPLETE"), None
    if sha is None or path is None:
        return "BODY_RECORD_INCOMPLETE", None
    full = os.path.realpath(os.path.join(REPO, path))
    if not full.startswith(os.path.realpath(REPO) + os.sep):
        return "PATH_OUTSIDE_REPOSITORY", None
    if not os.path.isfile(full):
        return "MISSING_FILE", None
    got, n = stream_sha(full)
    if e.get("bytes") is not None and n != e["bytes"]:
        return "SIZE_MISMATCH", {"bytes": n, "sha256": got}
    if got != sha:
        return "HASH_MISMATCH", {"bytes": n, "sha256": got}
    return "VERIFIED", {"bytes": n, "sha256": got}


def build():
    problems = []
    for name, (rel, want) in SOURCES.items():
        if sha_path(rel) != want:
            problems.append(f"SOURCE_CHANGED {name}: {rel}")
    cases, cp = census()
    problems += cp
    manifest = load_json(SOURCES["s0b3_manifest"][0])
    per_case, inventory = [], []
    for c in cases:
        entries = reuse_entries(manifest, c["cik"])
        per_case.append(dict(c, reuse=entries))
        for group, es in entries.items():
            for e in es:
                status, observed = verify_entry(e)
                inventory.append({"case": c["case"], "group": group, "url": e["url"], "http_status": e["http_status"],
                                  "recorded_bytes": e.get("bytes"), "recorded_sha256": e.get("sha256"),
                                  "local_path": e.get("local_path"), "status": status, "observed": observed})
    # A second, independent verification: the harness's own frozen-reuse verifier, on the same entries.
    flat = [e for c in per_case for es in c["reuse"].values() for e in es]
    harness_view = H3.verify_reuse(os.path.join(REPO, SOURCES["s0b3_manifest"][0]), SOURCES["s0b3_manifest"][1], flat,
                                   REPO)
    for item in inventory:
        hv = harness_view.get(item["url"], {})
        item["harness_verify_reuse"] = {"state": hv.get("state"), "reason": hv.get("reason")}
    groups_missing = [{"case": c["case"], "missing": [g for g, es in c["reuse"].items() if not es]} for c in per_case]
    candidate = {
        "artifact": "candidate_preregistration",
        "status": "CANDIDATE FOR OWNER REVIEW. NOT AN EXECUTION FREEZE. AUTHORIZES NO RUN.",
        "authorizes_run": False,
        "slice": "comparison metadata/snapshot slice, M1a -> M2 -> M1b only (proposal Revision 3 and section 9.1)",
        "decisions": {"recorded": ["D1", "D2 V-a", "D3 A1 upper bound only; FILED_ONLY permitted, labelled",
                                   "D4 VR-0", "D5 R1", "D6 configuration", "D8 storage and reporting",
                                   "D9 offline preparation"], "pending": ["D7", "D10"]},
        "T": H3.T.isoformat(),
        "step1_window_from": H3.STEP1_FROM.isoformat(),
        "configuration": {k: (list(v) if isinstance(v, tuple) else v) for k, v in H3.D6_CONFIG.items()},
        "selection": {"availability": "A1 filing-date upper bound only; no earliest bound (L(D) not adopted)",
                      "validation": "VR-0: four revenue refusals NOT_ASSESSED: CAPABILITY_ABSENT",
                      "reuse": "R1 frozen s0b3 vintage; no substitution after a reuse failure",
                      "acceptance_headers": 0, "revenue_concepts": list(REVENUE)},
        "census": {"source": SOURCES["q2_preregistration"][0], "source_sha256": SOURCES["q2_preregistration"][1],
                   "field": "issuers", "order": "as stated in the proposal and protocol section 2.1", "cases": per_case},
        "census_E": {"status": "UNRESOLVED", "question": "Q-CE"},
        "reuse_source": {"manifest": SOURCES["s0b3_manifest"][0], "manifest_sha256": SOURCES["s0b3_manifest"][1],
                         "retrieval_started_at": manifest.get("retrieval_started_at"),
                         "retrieval_finished_at": manifest.get("retrieval_finished_at"),
                         "recorded_user_agent": manifest.get("user_agent"),
                         "note": "retrieval times are not public availability"},
        "code_pins": {rel: sha_path(rel) for rel in CODE if os.path.isfile(os.path.join(REPO, rel))},
        "code_pins_missing": [rel for rel in CODE if not os.path.isfile(os.path.join(REPO, rel))],
        "input_pins": dict({rel: sha_path(rel) for rel in DOCUMENTS},
                           **{SOURCES[k][0]: SOURCES[k][1] for k in SOURCES}),
        "unresolved": UNRESOLVED,
        "build_problems": problems,
    }
    counts = {}
    for item in inventory:
        counts[item["status"]] = counts.get(item["status"], 0) + 1
    verification = {"artifact": "input_verification", "status": "PREPARATION ONLY. NO BODY PARSED.",
                    "manifest_sha256_matches": sha_path(SOURCES["s0b3_manifest"][0]) == SOURCES["s0b3_manifest"][1],
                    "counts": dict(sorted(counts.items())), "groups_without_entries": groups_missing,
                    "disagreements_with_harness_verifier": [
                        i["url"] for i in inventory
                        if (i["status"] in ("VERIFIED", "VERIFIED_NO_BODY")) !=
                        (i["harness_verify_reuse"]["state"] in ("REUSED_BODY", "NO_SUCH_CONCEPT", "UNAVAILABLE"))],
                    "entries": inventory}
    return candidate, verification


def dump(obj):
    return (json.dumps(obj, sort_keys=True, indent=1, ensure_ascii=False) + "\n").encode()


def markdown(candidate, verification):
    lines = ["# Reuse-input verification (preparation only)", "",
             "**Hash and size checks only. No response body was parsed or interpreted. This report authorizes no run.**",
             "", f"- s0b3 manifest `{candidate['reuse_source']['manifest']}`: sha256 "
             f"`{candidate['reuse_source']['manifest_sha256']}`, matches: {verification['manifest_sha256_matches']}",
             f"- Retrieved {candidate['reuse_source']['retrieval_started_at']} to "
             f"{candidate['reuse_source']['retrieval_finished_at']} (retrieval time, not public availability)",
             f"- Recorded User-Agent: `{candidate['reuse_source']['recorded_user_agent']}` (see Q-UA)",
             f"- Status counts: {verification['counts']}",
             f"- Disagreements between this check and harness_r3.verify_reuse: "
             f"{verification['disagreements_with_harness_verifier'] or 'none'}", "",
             "| Case | Submissions record | Archive pages | Revenue concepts |", "|---|---|---|---|"]
    by = {}
    for i in verification["entries"]:
        by.setdefault((i["case"], i["group"]), []).append(i["status"])
    for c in CENSUS_ORDER:
        cells = []
        for g in ("submissions", "archive_pages", "revenue_concepts"):
            st = by.get((c, g), [])
            cells.append(", ".join(f"{s} x{st.count(s)}" for s in sorted(set(st))) if st else "none recorded")
        lines.append(f"| {c} | " + " | ".join(cells) + " |")
    lines += ["", "## Unresolved", ""] + [f"- **{k}:** {v}" for k, v in candidate["unresolved"].items()]
    lines += ["", f"Build problems: {candidate['build_problems'] or 'none'}"]
    return ("\n".join(lines) + "\n").encode()


def verify():
    """Re-derives the candidate and verification and compares them with the files on disk."""
    cand, ver = build()
    diffs = []
    for path, obj in ((CANDIDATE, cand), (VERIFICATION_JSON, ver)):
        if not os.path.isfile(path):
            diffs.append(f"MISSING {os.path.basename(path)}")
            continue
        with open(path, "rb") as f:
            old = json.loads(f.read())
        for k in sorted(set(old) | set(obj)):
            if old.get(k) != json.loads(json.dumps(obj.get(k))):
                diffs.append(f"CHANGED {os.path.basename(path)}: {k}")
    return diffs


def write_create_or_verify(path, data):
    """Create-only; an existing file must be identical (never silently replaced)."""
    if os.path.exists(path):
        with open(path, "rb") as f:
            return "IDENTICAL" if f.read() == data else "DIFFERS"
    with open(path, "xb") as f:
        f.write(data)
    return "WRITTEN"


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "verify"
    if cmd == "build":
        cand, ver = build()
        results = {os.path.basename(p): write_create_or_verify(p, d) for p, d in
                   ((CANDIDATE, dump(cand)), (VERIFICATION_JSON, dump(ver)), (VERIFICATION_MD, markdown(cand, ver)))}
        print(json.dumps(results, sort_keys=True))
        return 0 if "DIFFERS" not in results.values() else 2
    if cmd == "verify":
        diffs = verify()
        print("\n".join(diffs) if diffs else "UNCHANGED: candidate preregistration and input verification re-derived "
                                             "byte-for-byte equivalent")
        return 1 if diffs else 0
    if cmd == "hash":
        with open(CANDIDATE, "rb") as f:
            print(hashlib.sha256(f.read()).hexdigest())
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
