"""Research-only manifest, facts and report writers for the metadata/snapshot slice (synthetic preparation only).

As stated in WRITERS_PREPARATION_NOTE.md. Renders a frozen run (durable ledger and raw store written by
storage_r2, plus any reuse input) into manifest.json, facts.jsonl and report.md, then a completion marker.
Rendering never dispatches a request, never starts a collection session, never writes the source ledger or raw files
and never resolves an unknown: results are re-derived by RenderRun, a harness_r3.Run whose decision rules are
unchanged and which overrides only acquisition and unrecorded planning.

Revision of 2026-11-02 (execution controls): rendering verifies every code pin recorded in the run binding, and every
module of this repository actually loaded, at the point of use (pins.check_code); refuses a preregistration other
than the run's; records the actual renderer as every loaded repository module; binds the completion marker to the
run, its freeze, authorization record and reuse manifest; labels a synthetic run and a real run from the binding;
discloses attempts withdrawn before dispatch; and artifact_set_status reports a set whose ledger has changed since
it was rendered as stale. Timing is the run timeline of clocked.ClockedRun (actual time within each session).
"""
import copy
import datetime as dt
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import harness_r3 as H3  # noqa: E402
import pins as PN  # noqa: E402
import storage_r2 as ST2  # noqa: E402
from investment_engine.point_in_time.period_identity import JsonNonNumericConstant, JsonNumberToken  # noqa: E402

FORMAT = "slice-artifacts-r1"
ARTIFACTS = ("manifest.json", "facts.jsonl", "report.md")
MARKER = "artifacts.complete.json"
TIMING_NOTE = ("run timeline in seconds: within a session, actual time from the injected clock (fake in synthetic runs); "
               "each session continues from the last recorded time, so time between sessions is not on it. Retrieval "
               "time only, never public availability")
WITHDRAWN = "WITHDRAWN_BEFORE_DISPATCH"
FAULT = None                # e.g. "writer:partial:1", "writer:after_artifact:2"; set only by the test driver
_COUNTS = {}


def crash_point(name):
    if FAULT is None:
        return
    _COUNTS[name] = _COUNTS.get(name, 0) + 1
    point, _, n = FAULT.rpartition(":")
    if point == name and _COUNTS[name] == int(n):
        os._exit(77)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def sha_file(name):
    with open(os.path.join(HERE, name), "rb") as f:
        return sha(f.read())


def json_value(v):
    """Exact, float-free JSON form of a decoded value."""
    if isinstance(v, JsonNumberToken):
        return {"json_number": v.text}
    if isinstance(v, JsonNonNumericConstant):
        return {"json_constant": v.name}
    if isinstance(v, dict):
        return {k: json_value(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [json_value(x) for x in v]
    if isinstance(v, (dt.date, dt.datetime)):
        return v.isoformat()
    return v


def canonical(obj):
    return json.dumps(json_value(obj), sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def out_dir(root):
    return os.path.join(root, "diagnostics", "comparison_metadata_snapshot")


# ------------------------------------------------------------------------------------------------------------
# Frozen inputs (read only). Any defect refuses rendering; a gap is exposed, never manufactured.
def load_frozen(root, reuse_input=None, expected_freeze_sha256=None):
    path = os.path.join(out_dir(root), "ledger.jsonl")
    if not os.path.isfile(path):
        return {"refused": ["NO_LEDGER"]}
    with open(path, "rb") as f:
        ledger_bytes = f.read()
    records, defects, _ = ST2.read_ledger(path)
    if defects:
        return {"refused": ["LEDGER_DEFECT"] + defects}
    if not records or records[0].get("type") != "run_binding":
        return {"refused": ["MISSING_BINDING"]}
    b = records[0]
    sdef = ST2.session_defects(records, b)
    if sdef:
        return {"refused": ["SESSION_DEFECT"] + sdef}
    if expected_freeze_sha256 is not None and \
            b.get("input_pins", {}).get("execution_freeze_sha256") != expected_freeze_sha256:
        return {"refused": ["PREREGISTRATION_IS_NOT_THIS_RUNS"]}
    mism, pin_check = code_pin_check(b.get("code_pins"))
    if mism:
        return {"refused": [f"BINDING_CODE_MISMATCH {m}" for m in mism]}
    raw_dir = ST2.layout(root, b["run_id"])["raw"]
    bdef, files = ST2.verify_bodies(records, raw_dir)
    if bdef:
        return {"refused": ["STORE_DEFECT"] + bdef}
    reused = [r for r in records if r["type"] == "reused"]
    want = b.get("input_pins", {}).get("reuse_manifest_sha256")
    reuse, entries = {}, {}
    if reused or want:
        if reuse_input is None:
            return {"refused": ["REUSE_INPUT_MISSING"]}
        if reuse_input["manifest_sha256"] != want:
            return {"refused": ["REUSE_INPUT_MISMATCH: manifest hash"]}
        reuse = H3.verify_reuse(reuse_input["manifest_path"], reuse_input["manifest_sha256"],
                                reuse_input["entries"], reuse_input["root"])
        entries = {e["url"]: e for e in reuse_input["entries"]}
        changed = sorted({r["url"] for r in reused if (reuse.get(r["url"], {}).get("state"), reuse.get(r["url"], {})
                                                      .get("reason")) != (r["state"], r["reason"])})
        if changed:
            return {"refused": [f"REUSE_INPUT_MISMATCH: {u}" for u in changed]}
    return {"refused": [], "records": records, "binding": b, "files": files, "raw_dir": raw_dir, "pin_check": pin_check,
            "orphans": ST2.find_orphans(raw_dir, set(files)), "reuse": reuse, "reuse_entries": entries,
            "ledger_sha256": sha(ledger_bytes), "ledger_lines": len(records)}


def code_pin_check(pins_):
    """-> (problems, description). A binding written by pipeline.py pins REPO-relative paths: every pinned file and
    every loaded repository module is checked (pins.check_code). The frozen storage drivers of the earlier campaigns
    write the dec43ae format (short names for files in this directory): only those pinned files are checked, and the
    manifest says so. pipeline.py render verifies the freeze's full pins as well, and refuses a legacy binding (it
    names no freeze)."""
    pins_ = pins_ or {}
    if any("/" not in k for k in pins_):
        mism = []
        for k, v in sorted(pins_.items()):
            p = os.path.join(HERE, k) if "/" not in k else os.path.join(PN.REPO, k)
            if not os.path.isfile(p) or PN.sha_file(p) != v:
                mism.append(k)
        return mism, "LEGACY_BINDING_FORMAT: pinned files only; loaded modules not checked"
    return PN.check_code(pins_), "PINNED_FILES_AND_LOADED_MODULES"


def unfinished_state(ledger, url, max_attempts):
    """The state of an item with no final state, from its recorded attempts and stops only:
    an attempt with no recorded end -> INTERRUPTED_ATTEMPT (its consumption is unknown);
    else the last recorded stop (for example LIMIT: ... or STOPPED: ...);
    else completed attempts with retries left -> UNFINISHED: RETRIES_REMAINING;
    else UNFINISHED: NOT_REACHED."""
    ends = {(e["session"], e["attempt"]) for e in ledger if e["type"] == "attempt_end" and e["url"] == url}
    starts = [e for e in ledger if e["type"] == "attempt_start" and e["url"] == url]
    if any((e["session"], e["attempt"]) not in ends for e in starts):
        return "INTERRUPTED_ATTEMPT"
    stops = [e["reason"] for e in ledger if e["type"] == "not_attempted" and e["url"] == url]
    limits = [r for r in stops if isinstance(r, str) and r.startswith("LIMIT")]
    if limits:                      # a reached limit carries forward; a later session's stop does not supersede it
        return limits[0]
    if stops:
        return stops[-1]
    if starts:
        return f"UNFINISHED: RETRIES_REMAINING ({len(starts)} of {max_attempts} attempts recorded)"
    return "UNFINISHED: NOT_REACHED"


def census_e_text(binding, case):
    """Disclosure only. Rendered from the binding when it records a census E; otherwise its absence is stated."""
    ce = binding.get("census_E")
    if isinstance(ce, dict) and isinstance(ce.get("values"), dict) and case in ce["values"]:
        return f"{ce['values'][case]} (source {ce.get('source')})"
    if isinstance(ce, dict) and ce.get("status"):
        return f"{ce['status']} in the binding ({ce.get('question', 'no source recorded')})"
    return "not recorded"


class RenderTransport:
    def get(self, url):
        raise RuntimeError("rendering never dispatches a request")


def render_ledger(frozen):
    """An in-memory copy: rendering never writes the source ledger. (A negative control replaces this.)"""
    return copy.deepcopy(frozen["records"])


class RenderRun(H3.Run):
    """harness_r3.Run with acquisition and unrecorded planning overridden; every decision rule unchanged."""

    def __init__(self, frozen):
        b = frozen["binding"]
        cases = [{"name": n, "cik": c, "census_E": census_e_text(b, n)} for n, c in b["cases"]]
        store = H3.RawStore()
        store.files = dict(frozen["files"])
        super().__init__(cases, RenderTransport(), render_ledger(frozen), store, session="RENDER",
                         authorization=b["authorization"], config=dict(b["config"]), reuse=frozen["reuse"])
        self.unrecorded_plans = []

    def acquire(self, case, url, kind):
        prior = self.acct()
        stored = url in self.raw_names and any(
            e["type"] == "attempt_end" and e["url"] == url and e["outcome"] == "ok" for e in self.ledger)
        if url in self.reuse or url in prior["final"] or stored:
            return super().acquire(case, url, kind)
        return unfinished_state(self.ledger, url, self.cfg["max_attempts"]), None, None

    def plan(self, case, step, computed, w=None):
        if H3.frozen_plan(self.ledger, case, step) is not None:
            return super().plan(case, step, computed, w)
        self.unrecorded_plans.append((case, step))
        return computed[0], computed[1], f"PLAN_NOT_RECORDED {step}: derived at render time; not formed by the run"


# ------------------------------------------------------------------------------------------------------------
def attempts_for(records, url):
    ends = {(e["session"], e["attempt"]): e for e in records if e["type"] == "attempt_end" and e["url"] == url}
    out = []
    for s in (e for e in records if e["type"] == "attempt_start" and e["url"] == url):
        end = ends.get((s["session"], s["attempt"]))
        out.append({"session": s["session"], "attempt": s["attempt"], "start_t": s["t"],
                    "end_t": end["t"] if end else None, "outcome": end["outcome"] if end else None,
                    "bytes": end["bytes"] if end else None, "sha256": end["sha256"] if end else None,
                    "raw": end.get("raw") if end else None, "completion": "RECORDED" if end else "NO_ATTEMPT_END"})
    return out


def item_record(frozen, url, kind, state, route, reason, extra=None):
    recs = frozen["records"]
    atts = attempts_for(recs, url)
    reused = [r for r in recs if r["type"] == "reused" and r["url"] == url]
    rec = {"url": url, "kind": kind, "state": state, "route": route, "reason": reason,
           "origin": "reused" if reused else ("fresh" if atts else "none"), "attempts": atts,
           "recorded_states": [{"session": e["session"], "state": e["state"]} for e in recs
                               if e["type"] == "item_state" and e["url"] == url],
           "recorded_stops": [{"session": e["session"], "reason": e["reason"]} for e in recs
                              if e["type"] == "not_attempted" and e["url"] == url]}
    if reused:
        v = frozen["reuse"].get(url, {})
        rec["reuse"] = {"frozen_entry": frozen["reuse_entries"].get(url), "verified_state": v.get("state"),
                        "verified_reason": v.get("reason"),
                        "recorded": [{"session": r["session"], "state": r["state"], "reason": r["reason"]}
                                     for r in reused]}
    obs = [{k: v for k, v in e.items() if k not in ("type", "url")} for e in recs
           if e["type"] == "transport_observation" and e["url"] == url]
    if obs:
        rec["transport_observations"] = obs
    if route == "STORED_UNSETTLED":
        rec["settled_at_render"] = "parsed state derived at render from the verified stored body; never recorded"
    rec.update(extra or {})
    return rec


def run_completeness(frozen, run, acct):
    reasons = []
    if acct["unknown_elapsed"]:
        reasons.append(f"UNCLOSED_SESSIONS:{len(acct['unknown_elapsed'])}")
    if acct["unknown_bytes"]:
        reasons.append(f"UNKNOWN_ATTEMPT_BYTES:{len(acct['unknown_bytes'])}")
    unfinished = []
    for c in run.cases:
        m, res = run.meta[c["name"]], run.results[c["name"]]
        states = [m["recent_state"]] + list(m["page_state"].values()) + list(res["concept_states"].values())
        unfinished += [s for s in states if isinstance(s, str) and (s == "INTERRUPTED_ATTEMPT"
                                                                     or s.startswith("UNFINISHED"))]
    limited = []
    for c in run.cases:
        m, res = run.meta[c["name"]], run.results[c["name"]]
        limited += [s for s in [m["recent_state"]] + list(m["page_state"].values()) +
                    list(res["concept_states"].values()) if isinstance(s, str) and s.startswith("LIMIT")]
    if unfinished:
        reasons.append(f"UNFINISHED_ITEMS:{len(unfinished)}")
    if run.unrecorded_plans:
        reasons.append(f"PLANS_NOT_RECORDED:{len(run.unrecorded_plans)}")
    settled = settled_at_render(run)
    if settled:
        reasons.append(f"SETTLED_AT_RENDER:{len(settled)}")
    if reasons:
        return {"status": "INCOMPLETE_RUN", "reasons": reasons}
    if limited:
        return {"status": "STOPPED_BY_LIMITS", "reasons": [f"RECORDED_LIMIT_STOPS:{len(limited)}"]}
    return {"status": "COMPLETE_RUN", "reasons": []}


def settled_at_render(run):
    """Items whose parsed state RenderRun settled from a verified stored body; the run never recorded it."""
    out = []
    for c in run.cases:
        m, res = run.meta[c["name"]], run.results[c["name"]]
        out += [(c["name"], n) for n, r in m["page_route"].items() if r == "STORED_UNSETTLED"]
        if m["recent_route"] == "STORED_UNSETTLED":
            out.append((c["name"], "submissions record"))
        out += [(c["name"], t) for t, r in res.get("concept_routes", {}).items() if r == "STORED_UNSETTLED"]
    return out


def case_items(frozen, run, case):
    name, cik = case["name"], case["cik"]
    m, res = run.meta[name], run.results[name]
    items = [item_record(frozen, H3.submissions_url(cik), "submissions", m["recent_state"], m["recent_route"],
                         m["recent_reason"])]
    seq = m["step1"] + m["step1_cap"] + m["step2"] + m["step2_cap"] + [p["name"] for p in m["order"]]
    ranges = {p["name"]: p["range"] for p in m["order"]}
    seen = set()
    for n in seq:
        if n in seen:
            continue
        seen.add(n)
        alloc = {"step1": ("PLANNED", m["step1"].index(n) + 1) if n in m["step1"] else
                 ("CAP" if n in m["step1_cap"] else None),
                 "step2": ("PLANNED", m["step2"].index(n) + 1) if n in m["step2"] else
                 ("CAP" if n in m["step2_cap"] else None)}
        items.append(item_record(frozen, H3.page_url(n), "page", m["page_state"].get(n, "NOT_PLANNED"),
                                 m["page_route"].get(n), m["page_reason"].get(n),
                                 {"name": n, "allocation": alloc, "range": ranges.get(n)}))
    for concept in H3.CONCEPTS:
        t = concept[1]
        items.append(item_record(frozen, H3.concept_url(cik, concept), "concept", res["concept_states"].get(t),
                                 res.get("concept_routes", {}).get(t), res.get("concept_defects", {}).get(t),
                                 {"concept": f"{concept[0]}:{t}"}))
    return items, [{"position": u["id"], "range": u["range"]} for u in m["unusable"]]


def rendered_by():
    """SR-3: the code that actually rendered: every module of this repository loaded in the rendering process."""
    return PN.loaded_repo_modules()


def run_label(b):
    return "SYNTHETIC_PREPARATION_RENDER" if b.get("synthetic", True) else "RESEARCH_RUN_RENDER"


def early_stops(recs):
    """session -> why it stopped before its work was done: an operator's signal (SR-S1), or the Q-CB systemic-failure
    stop with the items whose attempts failed in a row."""
    out = {}
    for e in recs:
        if e["type"] == "operator_stop":
            out[e["session"]] = {"by": "OPERATOR_SIGNAL", "signal": e.get("signal")}
        elif e["type"] == "systemic_stop":
            out[e["session"]] = {"by": "SYSTEMIC_FAILURE_STOP (Q-CB)", "items": e.get("items")}
    return out


def withdrawn_attempts(recs):
    return [(e["url"], e["attempt"], e["session"]) for e in recs
            if e["type"] == "attempt_end" and e.get("outcome") == WITHDRAWN]


def build_manifest(frozen, run):
    b, recs = frozen["binding"], frozen["records"]
    acct = H3.accounting(recs, "__RENDER__")
    stops = {e["session"]: e["t"] for e in recs if e["type"] == "session_stop"}
    cases = []
    for c in run.cases:
        items, unusable = case_items(frozen, run, c)
        m = run.meta[c["name"]]
        cases.append({"case": c["name"], "cik": c["cik"], "items": items, "unusable_descriptors": unusable,
                      "census_E": c["census_E"],
                      "case_work": "UNFINISHED" if unfinished_work({"items": items}) or any(
                          "PLAN_NOT_RECORDED" in n for n in m["plan_notes"]) else "RECORDED_OUTCOMES_ONLY",
                      "plan": {"step1": m["step1"], "step1_cap": m["step1_cap"], "step2": m["step2"],
                               "step2_cap": m["step2_cap"], "notes": m["plan_notes"]}})
    return {"artifact": "manifest", "format": FORMAT, "status": run_label(b),
            "timing_note": TIMING_NOTE, "rendered_by": rendered_by(), "code_pin_check": frozen["pin_check"],
            "run": {k: v for k, v in b.items() if k != "type"},
            "ledger": {"sha256": frozen["ledger_sha256"], "lines": frozen["ledger_lines"]},
            "sessions": [{"session": e["session"], "authorization": e["authorization"], "start_t": e["t"],
                          "stop_t": stops.get(e["session"]), "closed": e["session"] in stops,
                          "early_stop": early_stops(recs).get(e["session"])}
                         for e in recs if e["type"] == "session_start"],
            "accounting": {"known": {"aggregate_requests": acct["aggregate_requests"],
                                     "aggregate_bytes": acct["aggregate_bytes"],
                                     "closed_elapsed": round(acct["closed_elapsed"], 6)},
                           "withdrawn_before_dispatch": withdrawn_attempts(recs),
                           "unknown_bytes": acct["unknown_bytes"], "unknown_elapsed": acct["unknown_elapsed"],
                           "permits_requests": not acct["unknown_bytes"] and not acct["unknown_elapsed"]},
            "run_completeness": run_completeness(frozen, run, acct),
            "orphans": [dict(o, use="PRESERVED_NOT_EVIDENCE") for o in frozen["orphans"]],
            "cases": cases}


def row_source(frozen, run, case, tag):
    url = H3.concept_url(case["cik"], ("us-gaap", tag))
    ends = [e for e in frozen["records"] if e["type"] == "attempt_end" and e["url"] == url and e["outcome"] == "ok"]
    src = {"url": url, "route": run.results[case["name"]].get("concept_routes", {}).get(tag)}
    if url in frozen["reuse"]:
        fe = frozen["reuse_entries"].get(url) or {}
        src.update(origin="reused", response_sha256=fe.get("sha256"), raw=None,
                   reuse_entry={k: fe.get(k) for k in ("retrieved_at", "local_path", "http_status", "sha256")})
    elif ends:
        e = ends[-1]
        src.update(origin="fresh", response_sha256=e["sha256"], raw=e["raw"],
                   delivered_by={"session": e["session"], "attempt": e["attempt"]})
    else:
        src.update(origin="none", response_sha256=None, raw=None)
    return src


def classified(r):
    return {k: r[k] for k in ("primary", "duration", "kind", "elapsed_days", "end", "accn", "availability", "basis",
                              "reasons")}


def facts_rows(frozen, run):
    rows = []
    for c in run.cases:
        res = run.results[c["name"]]
        for (rid, fact), p1, p2 in zip(res["raw_rows"], res["pass1_rows"], res["pass2_rows"]):
            assert p1["id"] == p2["id"] == rid
            tag, rest = rid.split("/", 1)
            unit, idx = rest.rsplit("[", 1)
            rows.append({"case": c["name"], "cik": c["cik"], "concept": f"us-gaap:{tag}", "unit": unit,
                         "index": int(idx.rstrip("]")), "row_id": rid, "source": row_source(frozen, run, c, tag),
                         "fields": json_value(fact), "value_text": p2["value_text"],
                         "pass1": classified(p1), "pass2": classified(p2)})
    return rows


# ------------------------------------------------------------------------------------------------------------
def render_accounting_lines(man):
    a = man["accounting"]
    w = a.get("withdrawn_before_dispatch") or []
    return [f"- Known consumption: {a['known']['aggregate_requests']} attempt records counted against request limits"
            f" ({len(w)} of them withdrawn before dispatch: nothing sent), {a['known']['aggregate_bytes']} bytes,"
            f" {a['known']['closed_elapsed']} s of actual elapsed time in closed sessions",
            f"- UNKNOWN attempt bytes: {len(a['unknown_bytes'])} {a['unknown_bytes']}",
            f"- UNKNOWN session elapsed time: {len(a['unknown_elapsed'])} {a['unknown_elapsed']}",
            f"- New requests permitted under this authorization: {'yes' if a['permits_requests'] else 'NO'}"
            + ("" if a["permits_requests"] else " (unknown consumption; recovering completed work does not resolve it)")]


def render_membership_lines(res):
    if isinstance(res["U_s"], str):
        return [f"- U_s: {res['U_s']}"]
    mem = res["membership"]
    out = [f"- U_s determination: {res['U_s_determination'][0]} {res['U_s_determination'][1]}",
           f"- U_s known members: {len(mem['members'])} {mem['members']}",
           f"- Determined outside U_s by their own listings: {len(mem['non_members'])}",
           f"- Listing conflicts: {mem['listing_conflicts']}"]
    out += [f"- U_s membership UNRESOLVED {u['acc']}: {u['reasons']}; listings {u['listings']}"
            for u in mem["unresolved"]]
    out += [f"- Unidentified listing {u['source']}[{u['index']}]: {u['reasons']}" for u in mem["unidentified"]]
    return out


def selection_lines(res):
    fin = res["final"]
    if fin["outcome"] == "E_SELECTED":
        head = f"- Final selection: ESTABLISHED E = {fin['E']} ({fin['label']})"
    elif fin["outcome"] == "SELECTION_UNRESOLVED":
        head = (f"- Final selection: GAP: SELECTION_UNRESOLVED ({fin['label']}); provisional candidate only: "
                f"{fin['candidate']}")
    else:
        head = "- Final selection: GAP: NO_VISIBLE_ANNUAL_REVENUE"
    out = [head]
    for label in ("pass1", "pass2"):
        p = res[label]
        out.append(f"- {label.replace('pass', 'Pass ')}: {p['outcome']}; E {p['E']}; candidate {p['candidate']}; "
                   f"reasons {p['reasons']}")
    out.append(f"- Window anchor W: {res['W']}")
    return out


def support_lines(res, m):
    if res["final"]["outcome"] != "E_SELECTED":
        return []
    bases = sorted({r["basis"] for r in res["pass2_rows"] if r["primary"] == "CANDIDATE_SUPPORT"
                    and r["end"] == res["final"]["E"]})
    line = f"- Selection support at E: bases {bases}" + ("; FILED_ONLY support" if "FILED_ONLY" in bases else "")
    if m["recent_state"] != "PARSED":
        line += (f"; NO LISTING CROSS-CHECK: submissions record {m['recent_state']} ({m['recent_reason']}); bounded "
                 f"slice selection only")
    return [line]


def unfinished_work(man_case):
    """SR-5: items of this case whose work never reached a recorded outcome (not limits or caps, which are recorded
    run outcomes): interrupted attempts, retries remaining, items not reached, items stopped by unknown accounting."""
    return [(i.get("name") or i.get("concept") or "submissions record", i["state"]) for i in man_case["items"]
            if isinstance(i["state"], str) and (i["state"] == "INTERRUPTED_ATTEMPT" or i["state"].startswith("UNFINISHED")
                                                or i["state"].startswith("STOPPED"))]


def case_section(man_case, res, m):
    blockers = [(r["id"], r["end"], r["reasons"]) for r in res["pass2_rows"] if r["primary"] == "POTENTIAL_BLOCKER"]
    unfinished = [(i.get("name") or i.get("concept") or "submissions record", i["state"]) for i in man_case["items"]
                  if i["state"] not in ("PARSED", "NO_SUCH_CONCEPT", "NOT_PLANNED")]
    settled = [i.get("name") or i.get("concept") or "submissions record" for i in man_case["items"]
               if i.get("settled_at_render")]
    out = [f"### {man_case['case']} (CIK {man_case['cik']})", "", f"- Census E: {man_case['census_E']} (disclosure only)"]
    if settled:
        out.append(f"- Settled at render time from a verified stored body; the run recorded no parsed state: {settled}")
    sel = selection_lines(res)
    unf = unfinished_work(man_case)
    if unf or m["plan_notes"] and any("PLAN_NOT_RECORDED" in n for n in m["plan_notes"]):
        sel.insert(1, f"- RUN INCOMPLETE FOR THIS CASE: {len(unf)} item(s) unfinished {unf}"
                      f"{'; a plan was never recorded' if any('PLAN_NOT_RECORDED' in n for n in m['plan_notes']) else ''}"
                      f". The selection above is as of the recorded evidence only, not a completed-run result")
    out += sel + support_lines(res, m)
    out += [f"- Blockers (pass 2): {blockers}",
            f"- Submissions record: {m['recent_state']}" + (f" ({m['recent_reason']})" if m["recent_reason"] else ""),
            f"- Plan: step 1 {len(m['step1'])} pages, capped {m['step1_cap']}; step 2 {m['step2']}, capped "
            f"{m['step2_cap']}" + (f"; notes {m['plan_notes']}" if m["plan_notes"] else ""),
            f"- Metadata enumeration, notion (a): {res['notion_a']['outcome']} {res['notion_a'].get('label', '')} "
            f"{res['notion_a']['reasons']}".replace("  ", " ")]
    out += render_membership_lines(res)
    out += [f"- K(E, T): {res['K']}",
            "- Validation: " + "; ".join(f"{k} {v}" for k, v in res["validation"].items()),
            f"- Items not completed, capped or limited: {unfinished}", ""]
    return out


def build_report(frozen, run, man):
    rc = man["run_completeness"]
    if man["status"] == "SYNTHETIC_PREPARATION_RENDER":
        head = ["# Metadata and snapshot slice: rendered report (SYNTHETIC PREPARATION)", "",
                "Research-only rendering of a synthetic run. Not collection, not a preregistration, no real issuer "
                "data. Retrieval times are on the run timeline of a fake clock, not public availability. No "
                "issuer-level judgment is stated.", ""]
    else:
        head = ["# Metadata and snapshot slice: rendered report (RESEARCH RUN)", "",
                f"Research-only rendering of run {man['run']['run_id']} under authorization "
                f"{man['run']['authorization']}. Not a preregistration and not an eligibility, classification, "
                "comparison or PASS/FAIL result. Retrieval times are on the run timeline, not public availability. "
                "No issuer-level judgment is stated.", ""]
    out = head + [
           "## Run record", "",
           f"- Run {man['run']['run_id']}, authorization {man['run']['authorization']}",
           f"- Source ledger sha256 {man['ledger']['sha256']} ({man['ledger']['lines']} lines)",
           "- Sessions: " + "; ".join(f"{s['session']} {'closed' if s['closed'] else 'UNCLOSED'}"
                                      for s in man["sessions"])]
    out += render_accounting_lines(man)
    out += [f"- Run completeness: {rc['status']} {rc['reasons']} (whether every planned item reached a recorded final "
            f"state; it is not metadata completeness, U_s determination or K coverage, which are reported per case)"]
    over = [(i.get("name") or i.get("concept") or i["url"], o["elapsed_s"]) for c in man["cases"] for i in c["items"]
            for o in i.get("transport_observations", []) if o.get("exceeded_timeout")]
    if over:
        out.append(f"- Attempts that ran past the 30 s timeout under its decided reading (Q-TO A); their actual "
                   f"elapsed time is accounted in full: {over}")
    for ses in man["sessions"]:
        st = ses.get("early_stop")
        if st:
            out.append(f"- Session {ses['session']} stopped early: {st['by']}"
                       + (f" {st['signal']}" if st.get("signal") else "")
                       + (f"; attempts on these items failed in a row: {st['items']}" if st.get("items") else ""))
    wd = man["accounting"].get("withdrawn_before_dispatch") or []
    if wd:
        out.append(f"- Attempts withdrawn immediately before dispatch because a limit was reached after the attempt "
                   f"was recorded (nothing sent; counted against request limits): {wd}")
    out += [f"- Orphan {o['kind']} {o['name']} sha256 {o['sha256']} ({o['bytes']} bytes): preserved, not evidence"
            for o in man["orphans"]] or ["- Orphan bodies: none"]
    out += ["", "## Cases (binding order)", ""]
    for c, mc in zip(run.cases, man["cases"]):
        out += case_section(mc, run.results[c["name"]], run.meta[c["name"]])
    return "\n".join(out).rstrip("\n") + "\n"


def render(root, reuse_input=None, expected_freeze_sha256=None):
    """-> {"refused": [...]} or {"refused": [], "artifacts": {name: bytes}, "marker": bytes}. Writes nothing."""
    frozen = load_frozen(root, reuse_input, expected_freeze_sha256)
    if frozen["refused"]:
        return {"refused": frozen["refused"]}
    run = RenderRun(frozen).run()
    man = build_manifest(frozen, run)
    arts = {"manifest.json": (canonical(man) + "\n").encode(),
            "facts.jsonl": "".join(canonical(r) + "\n" for r in facts_rows(frozen, run)).encode(),
            "report.md": build_report(frozen, run, man).encode()}
    marker = (canonical({"format": FORMAT, "artifacts": {k: sha(v) for k, v in arts.items()},
                         "source_ledger_sha256": frozen["ledger_sha256"], "rendered_by": man["rendered_by"],
                         "run_id": man["run"]["run_id"], "authorization": man["run"]["authorization"],
                         "input_pins": man["run"].get("input_pins"), "status": man["status"],
                         "run_completeness": man["run_completeness"],        # SR-4: the set may be complete while
                         "permits_requests": man["accounting"]["permits_requests"]}) + "\n").encode()  # the run is not
    return {"refused": [], "artifacts": arts, "marker": marker}


# ------------------------------------------------------------------------------------------------------------
# Output protocol: compare first; create-only partials; link (never replace); marker last.
def compare_existing(d, contents):
    out = []
    for name, data in contents.items():
        p = os.path.join(d, name)
        if os.path.exists(p):
            with open(p, "rb") as f:
                if f.read() != data:
                    out.append(f"ARTIFACT_DIFFERS {name}")
    return out


def promote_artifact(part, final):
    try:
        os.link(part, final)
        return True
    except FileExistsError:
        return False


def write_sequence(names):
    return list(names)


def _fsync_dir(d):
    fd = os.open(d, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def write_one(d, name, data):
    n = 1
    while os.path.exists(os.path.join(d, f"{name}.partial.{n}")):
        n += 1
    part = os.path.join(d, f"{name}.partial.{n}")
    fd = os.open(part, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    try:
        half = len(data) // 2
        os.write(fd, data[:half])
        os.fsync(fd)
        crash_point("writer:partial")
        os.write(fd, data[half:])
        os.fsync(fd)
    finally:
        os.close(fd)
    if not promote_artifact(part, os.path.join(d, name)):
        with open(os.path.join(d, name), "rb") as f:
            if f.read() != data:
                raise RuntimeError(f"refusing to replace {name}")
    _fsync_dir(d)
    os.unlink(part)
    _fsync_dir(d)
    crash_point("writer:after_artifact")


def write_artifacts(root, rendered):
    d = out_dir(root)
    if rendered["refused"]:
        return {"status": "REFUSED", "refused": rendered["refused"], "written": [], "reused": [], "residue": []}
    contents = dict(rendered["artifacts"], **{MARKER: rendered["marker"]})
    differs = compare_existing(d, contents)
    if differs:
        return {"status": "REFUSED", "refused": differs, "written": [], "reused": [], "residue": residue(d)}
    written, reused = [], []
    for name in write_sequence(list(rendered["artifacts"]) + [MARKER]):
        if os.path.exists(os.path.join(d, name)):
            reused.append(name)
            continue
        write_one(d, name, contents[name])
        written.append(name)
    return {"status": "WRITTEN" if written else "VERIFIED_IDENTICAL", "refused": [], "written": written,
            "reused": reused, "residue": residue(d)}


def residue(d):
    return sorted(n for n in os.listdir(d) if ".partial." in n) if os.path.isdir(d) else []


def artifact_set_status(root):
    """Complete only if the marker exists and every hash it names matches the file present."""
    d = out_dir(root)
    p = os.path.join(d, MARKER)
    if not os.path.isfile(p):
        return "INCOMPLETE: NO_MARKER"
    with open(p, "rb") as f:
        mk = json.loads(f.read())
    lp = os.path.join(d, "ledger.jsonl")
    if not os.path.isfile(lp):
        return "INCOMPLETE: NO_LEDGER"
    with open(lp, "rb") as f:
        if sha(f.read()) != mk.get("source_ledger_sha256"):
            return "STALE: LEDGER_CHANGED_SINCE_RENDER"
    for name, h in mk["artifacts"].items():
        q = os.path.join(d, name)
        if not os.path.isfile(q):
            return f"INCOMPLETE: MISSING {name}"
        with open(q, "rb") as f:
            if sha(f.read()) != h:
                return f"INCOMPLETE: HASH_MISMATCH {name}"
    return "COMPLETE"
