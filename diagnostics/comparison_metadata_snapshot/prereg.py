"""Candidate preregistration and reuse-input verification for the metadata/snapshot slice (preparation only).

Commands (from the repository root, network blocked):
  python3 -I diagnostics/comparison_metadata_snapshot/prereg.py build    writes candidate_preregistration_vN.json and
                                                                       input_verification_vN.{json,md} (create-only),
                                                                       N = 8, or 9 once E-1 is made (see Version 8)
  python3 -I diagnostics/comparison_metadata_snapshot/prereg.py verify   re-derives everything and reports changes
  python3 -I diagnostics/comparison_metadata_snapshot/prereg.py hash     prints the candidate's sha256
  python3 -I diagnostics/comparison_metadata_snapshot/prereg.py freeze --run-id ID --user-agent-file F --out PATH
          builds an execution freeze from the current candidate, which must re-derive byte-for-byte (create-only).
          A freeze authorizes nothing: only an owner's D10 record naming its sha256 does. Not run in this campaign.
          It is refused (round 11, 2026-11-03) unless live execution is enabled in the code (E-1), every pinned file
          is committed as it is, and the User-Agent holds an e-mail address at a domain not reserved for
          documentation or testing. It prints the freeze's sha256 and the commit, for the D10 record.

Version 2 (2026-11-02). Version 1 (candidate_preregistration.json, sha256 874db812…, and input_verification.*) is kept
unchanged as the record of dec43ae; its code pins no longer match, because the transport, pipeline, writers and this
module changed and clocked.py and pins.py were added. Version 2 also pins every module of this repository that the
operator entry point loads (measured by importing it in a fresh process), and the Python runtime.

Version 3 (2026-11-03). Version 2 (candidate_preregistration_v2.json, sha256 67a0b974…, and input_verification_v2.*)
is kept unchanged; its pins of pipeline.py, pins.py and this module no longer match after self-review round 7
(reproduce_selfreview7.py): live --t0 refused, run and session IDs restricted to plain names, authorization IDs to one
printable line, duplicate JSON keys refused, every loaded repository module counted whatever its file type,
standard-library names refused in the repository's import directories, and SIGHUP handled as a clean stop. The
census, configuration, reuse entries and input pins are unchanged.

Version 4 (2026-11-03, later). Version 3 (candidate_preregistration_v3.json, sha256 20759943…) is kept unchanged; its
pins of pipeline.py and this module no longer match after self-review round 9 (reproduce_selfreview9.py): a real
document is refused outside `python3 -I`, and a live run is refused when its TLS trust store is set through the
environment or holds no CA certificate. The census, configuration, reuse entries and input pins are unchanged.

Version 5 (2026-11-03, round 10). Version 4 (candidate_preregistration_v4.json, sha256 0e1fe744…) is kept unchanged; its
pins of pipeline.py and this module no longer match after self-review round 10 (reproduce_selfreview10.py): a test
candidate deriver or run location is never combined with the real live I/O. The census, configuration, reuse
entries and input pins are unchanged.

Version 6 (2026-11-03). Version 5 (candidate_preregistration_v5.json, sha256 101654d2…) is kept unchanged. Version 6
records the owner questions decided on 2026-11-03 by Claude under the owner's delegation (field owner_questions):
Q-TO A and Q-CB decided, Q-FP, Q-RA and Q-RD settled, Q-CE accepted as unresolved for this run, N-1 to N-6 and U-1
acknowledged. It pins the Q-CB code (clocked.py, pipeline.py, writers.py, transport.py). E-1 was approved under the same
delegation, but this environment's permission system refused the change as a security weakening, so it was not made:
live execution stays unavailable, and E-1 returns to the owner with D7 and D10.

Version 7 (2026-11-03). Version 6 (sha256 b5b93937…) is kept unchanged. The module texts of transport.py and
pipeline.py now hold in either state of LIVE_EXECUTION_AVAILABLE, and the checks that depended on it follow its
committed state, so E-1 is now the one-line change of that flag (then a rebuilt candidate). The flag is unchanged
(False). The census, configuration, reuse entries, input pins and recorded decisions are unchanged.

Version 8 (2026-11-03, round 11). Version 7 (sha256 9075202a…) is kept unchanged; its pins of pins.py and this module no
longer match after self-review round 11 (reproduce_selfreview11.py): the cached bytecode of every loaded repository
source module is compared with its source at the point of use, and `freeze` refuses code without live execution, pinned
files that are not committed, and a contact with no e-mail address or at a reserved domain. The candidate version now
follows the committed state of transport.LIVE_EXECUTION_AVAILABLE: 8 while it is False, and 9 once the owner makes E-1,
which then needs no other code change before `build`. Version 9 records E-1 as made and supersedes version 8 by the
sha256 of the file on disk. The census, configuration, reuse entries, input pins and recorded decisions are unchanged.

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
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import netblock  # noqa: E402,F401
import slice_fixtures_r2  # noqa: E402,F401  (so `fixtures` resolves to this directory before the harness path)
import harness_r3 as H3  # noqa: E402
import pins as PN  # noqa: E402
import transport as TR  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
# The version follows the committed live-execution flag (E-1), read once at import: 8 while it is False, 9 once it is
# True. E-1 therefore needs no other code change before `build`; tests that set the flag later leave this unchanged.
LIVE_IN_CODE = TR.LIVE_EXECUTION_AVAILABLE is True
VERSION = 9 if LIVE_IN_CODE else 8
CANDIDATE = os.path.join(HERE, f"candidate_preregistration_v{VERSION}.json")
VERIFICATION_JSON = os.path.join(HERE, f"input_verification_v{VERSION}.json")
VERIFICATION_MD = os.path.join(HERE, f"input_verification_v{VERSION}.md")
_D = "diagnostics/comparison_metadata_snapshot/"
EARLIER = [{"file": _D + "candidate_preregistration_v7.json",
            "sha256": "9075202acb872c9dc1831c94b7d21e69e665c9b816ee2cf7e54dd6c596914185"},
           {"file": _D + "candidate_preregistration_v6.json",
            "sha256": "b5b93937700c10ee1a083b48ed11250792b11346f4ffb94dc6bf722e5c9dc939"},
           {"file": _D + "candidate_preregistration_v5.json",
            "sha256": "101654d25b1973a94f99858b4145fed453a9bb06726a77d31f5db090828a634b"},
           {"file": _D + "candidate_preregistration_v4.json",
            "sha256": "0e1fe7447ced3a66fdcf55e83f74fd6f24115e5086b9adf6ca9afb74febb88f2"},
           {"file": _D + "candidate_preregistration_v3.json",
            "sha256": "207599437497c25b64efd896f54e2da84c92ad6978ab1fdd44db498dcb3a1c0b"},
           {"file": _D + "candidate_preregistration_v2.json",
            "sha256": "67a0b97474e6224851a7d4c345de123265d35c82263b2963404624527d5939cd"},
           {"file": _D + "candidate_preregistration.json",
            "sha256": "874db81249fcc094590bb5bec79be78a528a7f00e1142131b877971a50d24bbb"}]
WHY = {8: "self-review round 11: cached bytecode compared with its source at the point of use; freeze refuses code "
          "without live execution, uncommitted pinned files and a contact with no e-mail address or at a reserved "
          "domain; the version follows the live-execution flag (unchanged, False); census, configuration, reuse "
          "entries, input pins and decisions unchanged",
       9: "E-1 made: transport.LIVE_EXECUTION_AVAILABLE is True in the pinned transport.py. Any other difference from "
          "version 8 is in the code pins and is to be reviewed with the freeze"}


def supersedes():
    """Version 8 supersedes version 7 by its recorded sha256. Version 9 supersedes version 8 by the sha256 of the file
    on disk (version 8 cannot record its own successor's predecessor hash in advance)."""
    if VERSION == 8:
        return dict(EARLIER[0], why=WHY[8], earlier=EARLIER[1:])
    prev = _D + "candidate_preregistration_v8.json"
    return {"file": prev, "sha256": sha_path(prev) if os.path.isfile(os.path.join(REPO, prev)) else "MISSING",
            "why": WHY[9], "earlier": EARLIER}


# Plain names: a run ID names the raw store's directory (storage_r2.layout), so it is never a path (SR7-2); a session
# ID is written into the rendered report, so it carries no line break or markup (SR7-7).
PLAIN_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}")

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
        "diagnostics/comparison_metadata_snapshot/netblock.py", "diagnostics/comparison_metadata_snapshot/clocked.py",
        "diagnostics/comparison_metadata_snapshot/pins.py",
        "diagnostics/comparison_feasibility_pilot/workflow_r3.py", "src/investment_engine/point_in_time/market_data.py",
        "src/investment_engine/point_in_time/period_identity.py")
REVENUE = ("us-gaap:Revenues", "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax")
UNRESOLVED = {
    "Q-CE": "Census E (disclosure only): no preregistration-metadata source fixes it. Protocol §2.1 says it is "
            "'recorded beside the selected E for comparison only'. Accepted as unresolved for this run (see "
            "owner_questions): it is rendered UNRESOLVED and never substituted.",
    "Q-UA": "D7: the SEC User-Agent contact. Not supplied; it must come from the owner (a real name and monitored "
            "address). The s0b3 vintage itself was retrieved with the placeholder User-Agent recorded in its manifest.",
    "E-1": "Enabling live execution in code (transport.LIVE_EXECUTION_AVAILABLE). Approved on 2026-11-03 under the "
           "owner's delegation, but this environment's permission system refused the change as a security "
           "weakening, so it was not made. It returns to the owner.",
    "D10": "Collection is not authorized. This candidate authorizes no run.",
}
if LIVE_IN_CODE:                                    # version 9: E-1 is read from the pinned code, not assumed
    del UNRESOLVED["E-1"]
OWNER_QUESTIONS = {
    "recorded_by": "Claude (claude-opus-5-5) on 2026-11-03, under the owner's delegation ('keep going ill let you make "
                   "the approvals'); not the owner personally. The owner may revise any entry before D10.",
    "Q-TO": "DECIDED: reading A. 30 s per blocking socket operation, and 30 s total per attempt checked before each "
            "body read; a read in progress is not interrupted, and a body that completes after 30 s is a timeout and "
            "is retried within the approved 3 attempts. The time actually consumed is accounted in full.",
    "Q-CB": "DECIDED: a session stops cleanly after attempts on 3 different items in a row end in a timeout, a "
            "connection failure or HTTP 403, after the last outcome and any final state are recorded. No per-item "
            "rule, limit, retry or backoff changes; unattempted work resumes in a later session.",
    "Q-FP": "SETTLED by D5 (R1): pages named by a reused record but absent from s0b3 are fetched fresh and labelled.",
    "Q-RA": "SETTLED by D6: Retry-After is recorded, not obeyed; the backoff stays 2 s then 4 s.",
    "Q-RD": "SETTLED by proposal section 5.2: a 3xx is a final UNAVAILABLE and is never followed.",
    "Q-CE": "ACCEPTED as unresolved for this run (disclosure only).",
    "acknowledged": "N-1 to N-6 and U-1, as recorded in DECISION_PACKET.md section 3.",
}


def module_closure():
    """REPO-relative path -> sha256 of every repository module that importing the operator entry point loads, measured
    in a fresh isolated process (the same set a run or render loads, apart from synthetic-only test tooling)."""
    code = ("import sys, json; sys.path.insert(0, %r); import pipeline, pins; "
            "print(json.dumps(pins.loaded_repo_modules()))" % HERE)
    p = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, check=True)
    return json.loads(p.stdout.strip().splitlines()[-1])


def slice_directory_pins():
    """Every source file in this directory (synthetic candidates also pin the test tooling that loads the pipeline)."""
    return {os.path.relpath(os.path.join(HERE, n), REPO): PN.sha_file(os.path.join(HERE, n))
            for n in sorted(os.listdir(HERE)) if n.endswith(".py") and not n.startswith("tmp_")}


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


DISCLOSED = {
    "pins": "Every session and every render re-verifies these pins, every loaded repository module (whatever its file "
            "type), the cached bytecode of each loaded source module, and the runtime at the point of use, and "
            "refuses on any difference before writing or "
            "dispatching; a file named like a standard-library module in the repository's import directories is "
            "refused too. A change to the s0b3 manifest therefore refuses the whole run, before proposal section "
            "5.4 rule 1's per-item MANIFEST_HASH_MISMATCH could apply. Hashes show unchanged bytes, not authorship.",
    "spacing": "Pacing (0.2 s) runs from the observed start of the previous attempt, and backoff from the recorded end "
               "of the item's previous attempt, on the run's clock. An attempt starts when its connection is opened "
               "(name resolution, connection and TLS set-up included), so the server's arrival times can differ "
               "from these by set-up time. A live session always continues the recorded timeline (--t0 is refused).",
    "systemic_stop": "Q-CB: a session stops cleanly after attempts on 3 different items in a row end in a timeout, "
                     "a connection failure or HTTP 403; the report and manifest name the stop and the items.",
    "environment": "A real document is checked and run only in a process started with python3 -I. A live run is "
                   "refused when its TLS trust store is set through SSL_CERT_FILE or SSL_CERT_DIR, or holds no CA "
                   "certificate. The interpreter build, its standard library, site-packages start-up files and the "
                   "OpenSSL version are not pinned.",
    "timeline": "Elapsed time is actual time within each session, from session_start to session_stop, including "
                "waits, oversleeping, slow reads, processing and storage. Time before session_start and between "
                "sessions is not counted (the approved measure is per session).",
    "withdrawn": "If the elapsed threshold is crossed after an attempt is recorded but before it is sent, it is "
                 "withdrawn (nothing sent) and still counted against the request limits by harness_r3 accounting.",
    "publication": "Rendering publishes the run's artifacts once; a later session of the same run is refused "
                   "(ARTIFACTS_PUBLISHED), so artifacts always describe the final ledger.",
    "unknown_consumption": "After a crash the run stays STOPPED: ACCOUNTING_UNKNOWN; no recovery disposition is "
                           "implemented. Completed work is still rendered and the run is reported INCOMPLETE_RUN.",
}


def make_freeze(candidate_bytes, run_id, user_agent):
    """An execution freeze: the reviewed candidate's bytes, parsed and embedded unchanged, with the run ID and the D7
    User-Agent. It authorizes nothing. The authorization record (D10) names the freeze's own sha256."""
    cand = json.loads(candidate_bytes)
    synthetic = cand.get("artifact") == "synthetic_candidate"
    if dump(cand) != candidate_bytes:
        raise ValueError("candidate bytes are not in canonical form")
    return {"artifact": "execution_freeze", "synthetic": synthetic, "authorizes_run": False,
            "status": ("SYNTHETIC TEST FREEZE" if synthetic else "EXECUTION FREEZE FOR OWNER AUTHORIZATION") +
                      ". AUTHORIZES NOTHING: a D10 authorization record naming this file's sha256 is required.",
            "candidate_sha256": hashlib.sha256(candidate_bytes).hexdigest(), "candidate": cand,
            "run_id": run_id, "user_agent": user_agent}


# SR11-4: D7 is a real name and a monitored e-mail address (DECISION_PACKET.md section 2). Structural checks only.
EMAIL_ADDRESS = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)")
RESERVED_DOMAINS = ("example.com", "example.net", "example.org")              # RFC 2606
RESERVED_TOP_LEVEL = ("example", "invalid", "localhost", "test", "local")     # RFC 2606, RFC 6761, RFC 6762


def contact_problems(ua):
    """An e-mail address must be present, and none may be at a domain reserved for documentation or testing, which
    nobody can monitor. Whether the contact is the right one remains the owner's decision (D7)."""
    domains = [m.group(1).lower() for m in EMAIL_ADDRESS.finditer(ua)]
    if not domains:
        return ["USER_AGENT_NO_EMAIL_ADDRESS"]
    return [f"USER_AGENT_RESERVED_DOMAIN {d}" for d in domains if d.rsplit(".", 1)[-1] in RESERVED_TOP_LEVEL or
            any(d == r or d.endswith("." + r) for r in RESERVED_DOMAINS)]


def live_execution_available():
    """SR11-2: transport.LIVE_EXECUTION_AVAILABLE as loaded now (E-1)."""
    return TR.LIVE_EXECUTION_AVAILABLE is True


def pinned_paths(candidate):
    """REPO-relative paths whose bytes a freeze of this candidate fixes: code and input pins, the candidate and its
    input verification."""
    own = [os.path.relpath(p, REPO) for p in (CANDIDATE, VERIFICATION_JSON, VERIFICATION_MD)]
    return sorted(set(candidate.get("code_pins") or {}) | set(candidate.get("input_pins") or {}) | set(own))


def uncommitted(paths, repo=REPO):
    """SR11-3: the paths not committed as they are (changed against HEAD, staged or not; untracked; or ignored), so
    the bytes a freeze fixes are bytes a reviewer can read in a commit."""
    p = subprocess.run(["git", "-C", repo, "status", "--porcelain=v1", "--untracked-files=all", "--ignored=matching",
                        "--"] + list(paths), capture_output=True, text=True)
    if p.returncode != 0:
        return ["GIT_STATE_UNKNOWN"]
    return sorted(f"PINNED_FILE_NOT_COMMITTED {ln[3:]}" for ln in p.stdout.splitlines() if ln.strip())


def head_commit(repo=REPO):
    p = subprocess.run(["git", "-C", repo, "rev-parse", "HEAD"], capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else None


def freeze_refusals(candidate, ua):
    """Round 11 (2026-11-03): what `freeze` refuses beyond a run ID that is not a plain name, a candidate that does
    not re-derive, and a User-Agent that transport.validate_user_agent refuses."""
    problems = contact_problems(ua)                                    # SR11-4
    if not live_execution_available():                                 # SR11-2: E-1 comes before the freeze
        problems.append("LIVE_EXECUTION_UNAVAILABLE_IN_CODE")
    return problems + uncommitted(pinned_paths(candidate))             # SR11-3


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
                                   "D9 offline preparation"] +
                     (["E-1 live execution enabled in the pinned code"] if LIVE_IN_CODE else []),
                     "pending": ["D7", "D10"]},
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
        "code_pins": dict(module_closure(), **{rel: sha_path(rel) for rel in CODE
                                               if os.path.isfile(os.path.join(REPO, rel))}),
        "code_pins_missing": [rel for rel in CODE if not os.path.isfile(os.path.join(REPO, rel))],
        "runtime": PN.runtime(),
        "candidate_version": VERSION, "supersedes": supersedes(),
        "disclosed_behaviour": DISCLOSED,
        "input_pins": dict({rel: sha_path(rel) for rel in DOCUMENTS},
                           **{SOURCES[k][0]: SOURCES[k][1] for k in SOURCES}),
        "unresolved": UNRESOLVED,
        "owner_questions": OWNER_QUESTIONS,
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
    if cmd == "freeze":
        import argparse
        ap = argparse.ArgumentParser(prog="prereg.py freeze")
        ap.add_argument("--run-id", required=True)
        ap.add_argument("--user-agent-file", required=True)
        ap.add_argument("--out", required=True)
        a = ap.parse_args(argv[2:])
        if not PLAIN_NAME.fullmatch(a.run_id):
            print(json.dumps({"status": "REFUSED", "refused": ["RUN_ID_NOT_A_PLAIN_NAME"]}))
            return 3
        diffs = verify()
        if diffs:
            print(json.dumps({"status": "REFUSED", "refused": ["CANDIDATE_NOT_CURRENT"] + diffs}))
            return 3
        with open(a.user_agent_file, "r", encoding="ascii") as f:
            ua = f.read().strip()
        try:
            TR.validate_user_agent(ua)
        except TR.UserAgentRefused as e:
            print(json.dumps({"status": "REFUSED", "refused": [str(e)]}))
            return 3
        with open(CANDIDATE, "rb") as f:
            cbytes = f.read()
        refused = freeze_refusals(json.loads(cbytes), ua)
        if refused:
            print(json.dumps({"status": "REFUSED", "refused": refused}))
            return 3
        freeze = make_freeze(cbytes, a.run_id, ua)
        res = write_create_or_verify(a.out, dump(freeze))
        print(json.dumps({"status": res, "sha256": hashlib.sha256(dump(freeze)).hexdigest(), "run_id": a.run_id,
                          "commit": head_commit()}))
        return 0 if res != "DIFFERS" else 2
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
