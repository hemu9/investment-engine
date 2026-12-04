"""Comparison metadata and snapshot slice: offline research harness, REVISION 3 (synthetic repair only).

Revision 3 (a copy of harness_r2.py, which is kept byte-for-byte) repairs two defects reproduced against revision 2
(reproduce_r2.py, output_reproduce_r2.txt):
  R3-1 U_s membership is three-valued. A listing whose filing-date upper bound U(D) exceeds T leaves membership
       UNRESOLVED (AVAILABILITY_UNRESOLVED): no earliest-publication bound exists, so U(D) > T never establishes
       non-membership. Only a definitively failed form or filing-date test establishes it. Agreement among
       listings never turns an unresolved predicate into a determined result;
  R3-2 the approved request spacing is carried across sessions: the latest dispatch recorded in the ledger, for any
       URL, bounds the next dispatch, and limits are rechecked after the resulting wait.
It also states explicitly, in the report, when E rests on FILED_ONLY support with no listing cross-check because
the submissions record is unusable (owner disposition, 2026-11-01).

Revision 2 repaired five defect groups reproduced against revision 1 (harness.py at 18bc155, kept byte-for-byte; see
reproduce_r1.py and output_reproduce_r1.txt):
  1. planning, acquisition/reuse, parsing and incorporation are separate steps. Every planned page with a usable
     body contributes its listings whatever its delivery route (fresh, verified reuse, prior session, stored);
     unavailable, refused and unparseable states are preserved, never refetched and never read as empty;
  2. the step-1 and step-2 page plans are frozen in the ledger and reused on restart; no restart expands coverage;
  3. limits are checked again immediately before dispatch, after pacing and backoff; a completed attempt with
     unknown bytes blocks new requests in the current session as in later ones;
  4. a submissions record is bound to the requested census CIK; listing fields are validated, and malformed ones
     become explicit, retained limitations rather than crashes or silently usable evidence;
  5. U_s reporting separates known members, determined non-members, unresolved membership and unidentified
     listings; metadata completeness is reported apart from U_s determination.

Design: docs/COMPARISON_METADATA_SNAPSHOT_SLICE_PROPOSAL.md, Revision 3 (decisions D1-D6, D8, D9 of 2026-10-31).
No network access (no transport of its own); no disk writes. Collection (D10) and analysis of real issuer facts,
including reused responses, are NOT authorized. Research only: no canonical store, production record or schema.
"""
import datetime as dt
import hashlib
import json
import os
import re
import sys

REVISION = "r3"
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))

# Pinned existing pure helpers (unchanged from revision 1). A mismatch is refused.
PINNED_HELPERS = {
    "src/investment_engine/point_in_time/market_data.py":
        "5fb7efd3db56cdae2dba5780d86bb38e4398736b5f54444594380102a46ca160",
    "src/investment_engine/point_in_time/period_identity.py":
        "6f360c69f3c97231217a010fcf065112d8ea0480330bf2c76c81d0792e92ab1b",
    "diagnostics/comparison_feasibility_pilot/workflow_r3.py":
        "ce1ef1e946b90092792413413c0625976bf0a6e3f4bedc792d8ebeac56a2c7e2",
}


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def verify_pins():
    out = {}
    for rel, want in PINNED_HELPERS.items():
        with open(os.path.join(REPO, rel), "rb") as f:
            got = sha256_bytes(f.read())
        if got != want:
            raise RuntimeError(f"pinned helper changed: {rel} {got} != {want}")
        out[rel] = got
    return out


verify_pins()
for _p in (os.path.join(REPO, "src"), os.path.join(REPO, "diagnostics", "comparison_feasibility_pilot")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from investment_engine.point_in_time.market_data import REVENUE_CONCEPTS as ENGINE_REVENUE_CONCEPTS  # noqa: E402
from investment_engine.point_in_time.market_data import decode_sec_json  # noqa: E402
from investment_engine.point_in_time.period_identity import (  # noqa: E402
    DURATION_CLASSIFICATION_RULE_VERSION, FactValueRefusal, JsonNumberToken, classify_elapsed_days, fact_value_token,
)
import workflow_r3 as r3  # noqa: E402  (frozen pure helpers; not modified)

# ---------------------------------------------------------------------------------------------------------------
T = dt.datetime(2026, 10, 1, tzinfo=dt.timezone.utc)
T_DATE = T.date()
STEP1_FROM = T_DATE - dt.timedelta(days=730)
UB_TZ = dt.timezone(dt.timedelta(hours=-5))
CONCEPTS = (("us-gaap", "Revenues"), ("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax"))
assert CONCEPTS == tuple(ENGINE_REVENUE_CONCEPTS), "pinned concept list differs from the engine's"
assert DURATION_CLASSIFICATION_RULE_VERSION == "2"

S0B3_MANIFEST = "diagnostics/s0b3_restatement_incidence/fetch_manifest.json"
S0B3_MANIFEST_SHA256 = "e176e231d8b9cbe33ac56f60c2b14696706e4c54f84e754f2edb6c9d1332b672"

D6_CONFIG = {
    "step1_cap": 20, "step2_cap": 6, "headers": 0,
    "per_case_requests": 35, "aggregate_requests": 400,
    "case_bytes": 15_000_000, "aggregate_bytes": 200_000_000, "elapsed_seconds": 7200.0,
    "max_attempts": 3, "backoff": (2.0, 4.0), "min_interval": 0.2, "timeout": 30.0,
}
RETRYABLE = {"timeout", "connection"}
ANSWERED = {"PARSED", "NO_SUCH_CONCEPT"}
BODY_STATES = {"BODY", "PARSED", "UNPARSEABLE", "UNUSABLE_IDENTITY"}
RECHECK_BEFORE_DISPATCH = True          # repair 3; a negative control switches it off
VALIDATION_VR0 = {
    "VALUE_CONFLICT": "NOT_ASSESSED: CAPABILITY_ABSENT",
    "MISSING_PERIOD_IDENTITY": "NOT_ASSESSED: CAPABILITY_ABSENT",
    "REPORTED_IDENTITY_CONFLICT": "NOT_ASSESSED: CAPABILITY_ABSENT",
    "UNSUITABLE_BASIS": "NOT_ASSESSED: CAPABILITY_ABSENT",
    "NO_NET_DEBT_AT_E": "NOT_ASSESSED_PREREQUISITE",
    "snapshot": "not validated",
}


def submissions_url(cik):
    return f"https://data.sec.gov/submissions/CIK{cik:010d}.json"


def page_url(name):
    return f"https://data.sec.gov/submissions/{name}"


def concept_url(cik, concept):
    return f"https://data.sec.gov/api/xbrl/companyconcept/CIK{cik:010d}/{concept[0]}/{concept[1]}.json"


# ---------------------------------------------------------------------------------------------------------------
# Availability: A1, upper bound only (unchanged from revision 1).
def upper_bound(d):
    return dt.datetime(d.year, d.month, d.day, 23, 59, 59, tzinfo=UB_TZ)


def availability(filed_dates, listing_dates):
    dates = set(filed_dates) | set(listing_dates)
    if not dates:
        return {"state": "NO_AVAILABILITY_BOUND", "date": None, "basis": None}
    if len(dates) > 1:
        return {"state": "AVAILABILITY_CONFLICT", "date": None, "basis": None,
                "dates": sorted(x.isoformat() for x in dates)}
    (d,) = dates
    basis = "CROSS_CHECKED" if filed_dates and listing_dates else ("FILED_ONLY" if filed_dates else "LISTING_ONLY")
    state = "VISIBLE" if upper_bound(d) <= T else "AVAILABILITY_UNRESOLVED"
    return {"state": state, "date": d.isoformat(), "basis": basis}


# ---------------------------------------------------------------------------------------------------------------
# Repair 4: submissions identity and listing validation.
CIK_TEXT = re.compile(r"[0-9]{1,10}")


def submissions_identity(doc, cik):
    """None when the record names the requested CIK; otherwise the reason it is unusable.
    Supported representations of `cik`: a JSON string of 1-10 ASCII decimal digits (leading zeros allowed), or a
    JSON integer (not a boolean). Nothing else is interpreted. Whether real records use one of these has not been
    verified here: no real record is parsed."""
    if not isinstance(doc, dict) or "cik" not in doc:
        return "MISSING_CIK"
    v = doc["cik"]
    if isinstance(v, bool):
        return "MALFORMED_CIK"
    if isinstance(v, int):
        value = v
    elif isinstance(v, str) and CIK_TEXT.fullmatch(v):
        value = int(v)
    else:
        return "MALFORMED_CIK"
    return None if value == cik else "MISMATCHED_CIK"


def parse_submissions(body, cik):
    """-> (state, payload, reason). Shape first (frozen r3 helper), then identity."""
    parsed = r3.parse_recent(body)
    if parsed is None:
        return "UNPARSEABLE", None, "NOT_A_SUBMISSIONS_RECORD"
    why = submissions_identity(json.loads(body.decode("utf-8")), cik)
    if why:
        return "UNUSABLE_IDENTITY", None, why
    rows, files, _, _ = parsed
    return "PARSED", (rows, files), None


def parse_page(body):
    rows = r3.parse_page(body)
    return ("PARSED", rows, None) if rows is not None else ("UNPARSEABLE", None, "NOT_A_COLUMN_BLOCK")


def validate_listing(source, index, row):
    """One listing, validated field by field. Its raw values and every reason are kept; a malformed field is
    never read as a value."""
    reasons = []
    acc = row.get("accessionNumber")
    if not (isinstance(acc, str) and acc and acc.strip() == acc):
        reasons.append("ACCESSION_MALFORMED")
        acc = None
    fd = r3.parse_date(row.get("filingDate"))
    if fd is None:
        reasons.append("FILING_DATE_MALFORMED")
    form = row.get("form")
    if not (isinstance(form, str) and form):
        reasons.append("FORM_MALFORMED")
        form = None
    doc = row.get("primaryDocument")
    if not isinstance(doc, str):
        reasons.append("PRIMARY_DOCUMENT_MALFORMED")
    if not isinstance(row.get("reportDate"), str):
        reasons.append("REPORT_DATE_MALFORMED")
    return {"source": source, "index": index, "acc": acc, "date": fd, "form": form,
            "doc": doc if isinstance(doc, str) else None, "raw": dict(row), "reasons": reasons}


def accession_evidence(raw_rows, listings):
    """-> accn -> (filed dates, listing dates, listing defects). A listing with a malformed date neither confirms
    nor contradicts; its defect is attached to the accession's rows."""
    ev = {}
    for _, fact in raw_rows:
        accn = fact.get("accn")
        if isinstance(accn, str) and accn:
            d = r3.parse_date(fact.get("filed"))
            entry = ev.setdefault(accn, (set(), set(), []))
            if d:
                entry[0].add(d)
    for rec in listings:
        if rec["acc"] is not None and rec["acc"] in ev:
            if rec["date"] is not None:
                ev[rec["acc"]][1].add(rec["date"])
            else:
                ev[rec["acc"]][2].append(f"LISTING_DATE_MALFORMED@{rec['source']}[{rec['index']}]")
    return ev


# ---------------------------------------------------------------------------------------------------------------
# Row classification and selection (unchanged rules from revision 1; listing defects added as reasons).
def duration_status(fact):
    reasons, start, end = [], fact.get("start"), fact.get("end")
    s, e = r3.parse_date(start), r3.parse_date(end)
    if end is None:
        reasons.append("END_MISSING")
    elif e is None:
        reasons.append("END_UNPARSEABLE")
    if start is None:
        reasons.append("START_MISSING")
    elif s is None:
        reasons.append("START_UNPARSEABLE")
    if s and e and s > e:
        reasons.append("START_AFTER_END")
    if s and e and s <= e:
        kind = classify_elapsed_days((e - s).days)
        return ("KNOWN_ANNUAL" if kind == "ANNUAL" else "KNOWN_NON_ANNUAL"), kind, (e - s).days, reasons, e
    return "DURATION_UNKNOWN", None, None, reasons, e


def classify_row(row_id, fact, ev):
    duration, kind, days, reasons, e = duration_status(fact)
    value_text = None
    if fact.get("val") is None:
        reasons.append("VALUE_MISSING")
    else:
        tok = fact_value_token(fact["val"])
        if isinstance(tok, FactValueRefusal):
            reasons.append(f"VALUE_REFUSED:{tok.value}")
        else:
            value_text = tok.text
    accn = fact.get("accn")
    has_accn = isinstance(accn, str) and bool(accn)
    if not has_accn:
        reasons.append("ACCESSION_MISSING")
    if fact.get("filed") is None:
        reasons.append("FILED_MISSING")
    elif r3.parse_date(fact.get("filed")) is None:
        reasons.append("FILED_UNPARSEABLE")
    if has_accn:
        filed, listed, defects = ev.get(accn, (set(), set(), []))
        avail = availability(filed, listed)
        reasons += defects
    else:
        d = r3.parse_date(fact.get("filed"))
        avail = availability({d} if d else set(), set())
    if avail["state"] != "VISIBLE":
        reasons.append(avail["state"])
    if duration == "KNOWN_NON_ANNUAL":
        primary = "OUTSIDE_DEFINITION"
    elif duration == "KNOWN_ANNUAL" and value_text is not None and has_accn and avail["state"] == "VISIBLE":
        primary = "CANDIDATE_SUPPORT"
    else:
        primary = "POTENTIAL_BLOCKER"
    return {
        "id": row_id, "primary": primary, "duration": duration, "kind": kind, "elapsed_days": days,
        "end": e.isoformat() if e else None, "accn": accn if has_accn else None, "value_text": value_text,
        "availability": avail, "basis": avail.get("basis") if avail["state"] == "VISIBLE" else None,
        "reasons": reasons,
    }


def parse_concept(body, cik, concept):
    try:
        doc = decode_sec_json(body)
    except ValueError:
        return None, "INVALID_JSON"
    if not isinstance(doc, dict) or not isinstance(doc.get("units"), dict):
        return None, "NOT_A_COMPANYCONCEPT_RESPONSE"
    c = doc.get("cik")
    if not isinstance(c, JsonNumberToken) or c.text != str(cik):
        return None, "MISMATCHED_CIK"
    if doc.get("taxonomy") != concept[0] or doc.get("tag") != concept[1]:
        return None, "MISMATCHED_TAG"
    rows = []
    for unit in sorted(doc["units"]):
        facts = doc["units"][unit]
        if not isinstance(facts, list) or any(not isinstance(f, dict) for f in facts):
            return None, "NOT_A_COMPANYCONCEPT_RESPONSE"
        rows += [(f"{concept[1]}/{unit}[{i}]", f) for i, f in enumerate(facts)]
    return rows, None


def classify_rows(raw_rows, listings):
    ev = accession_evidence(raw_rows, listings)
    return [classify_row(rid, fact, ev) for rid, fact in raw_rows]


def select(concept_states, rows):
    incomplete = [(c, s) for c, s in concept_states.items() if s not in ANSWERED]
    support = [r for r in rows if r["primary"] == "CANDIDATE_SUPPORT"]
    blockers = [r for r in rows if r["primary"] == "POTENTIAL_BLOCKER"]
    c = max((r["end"] for r in support), default=None)
    later = [b for b in blockers if b["end"] is None or c is None or b["end"] > c]
    base = {"candidate": c,
            "support_at_C": sorted(r["id"] for r in support if r["end"] == c),
            "blockers_at_C": sorted(b["id"] for b in blockers if c and b["end"] == c)}
    if not incomplete and c and not later:
        return dict(base, outcome="E_SELECTED", E=c, reasons=[])
    if not incomplete and c is None and not blockers:
        return dict(base, outcome="NO_VISIBLE_ANNUAL_REVENUE", E=None, reasons=[])
    reasons = [f"CONCEPT_INCOMPLETE {c_}:{s}" for c_, s in incomplete]
    reasons += [f"{'UNPLACEABLE' if b['end'] is None else 'BLOCKER@' + b['end']} {b['id']} "
                f"[{','.join(b['reasons']) or b['duration']}]" for b in later]
    return dict(base, outcome="SELECTION_UNRESOLVED", E=None, reasons=reasons)


def finalize(p1, p2, w):
    if p2["outcome"] == "E_SELECTED":
        if w is not None and p2["E"] < w:
            return {"outcome": "SELECTION_UNRESOLVED", "E": None, "label": "ORDER_CHECK_FAILED", "candidate": p2["E"]}
        if p1["outcome"] == "E_SELECTED":
            label = "CONFIRMED" if p1["E"] == p2["E"] else "LATE_CHANGE"
        else:
            label = "LATE_RESOLUTION"
        return {"outcome": "E_SELECTED", "E": p2["E"], "label": label, "candidate": None}
    if p2["outcome"] == "NO_VISIBLE_ANNUAL_REVENUE":
        return {"outcome": "NO_VISIBLE_ANNUAL_REVENUE", "E": None, "label": None, "candidate": None}
    label = "LATE_EVIDENCE_CHANGE" if p1["outcome"] == "E_SELECTED" else "REMAINED_UNRESOLVED"
    return {"outcome": "SELECTION_UNRESOLVED", "E": None, "label": label, "candidate": p2["candidate"]}


# ---------------------------------------------------------------------------------------------------------------
# Repair 5: U_s membership, with unresolved membership kept apart from determined results.
def listing_decision(r, e_date):
    """R3-1: one well-formed listing's U_s decision, three-valued. Returns (True | False | None, reasons).
    False only when a test definitively fails (form outside the four forms, or filed before E); True only when
    every test holds, including U(D) <= T; None when the only open test is availability (U(D) > T)."""
    if r["form"] not in r3.FORMS:
        return False, []
    if r["date"] < e_date:
        return False, []
    if upper_bound(r["date"]) <= T:
        return True, []
    return None, [f"AVAILABILITY_UNRESOLVED@{r['date'].isoformat()}"]


def us_membership(listings, e):
    """A listing set's U_s decision per accession. Determined only when every listing of the accession is well
    formed and every listing gives the same determined decision. A malformed field or unresolved availability
    leaves membership unresolved, with every reason kept; it is never read as non-membership, and agreement among
    listings does not resolve it. Listings without a usable accession are reported as unidentified."""
    e_date = dt.date.fromisoformat(e)
    groups, unidentified = {}, []
    for rec in listings:
        if rec["acc"] is None:
            unidentified.append({"source": rec["source"], "index": rec["index"], "raw": rec["raw"],
                                 "reasons": rec["reasons"]})
        else:
            groups.setdefault(rec["acc"], []).append(rec)
    out = {"members": [], "non_members": [], "unresolved": [], "unidentified": unidentified, "listing_conflicts": []}
    for acc in sorted(groups):
        recs = groups[acc]
        differ = len({(json.dumps(r["raw"].get("form")), json.dumps(r["raw"].get("filingDate"))) for r in recs}) > 1
        if differ:
            out["listing_conflicts"].append(acc)
        decisions, reasons = set(), []
        for r in recs:
            if r["form"] is None or r["date"] is None:
                decisions.add(None)
                reasons += [x for x in r["reasons"] if x in ("FORM_MALFORMED", "FILING_DATE_MALFORMED")]
            else:
                d, why = listing_decision(r, e_date)
                decisions.add(d)
                reasons += why
        if None in decisions or len(decisions) > 1:
            if differ:
                reasons.append("CONFLICTING_LISTINGS")
            out["unresolved"].append({"acc": acc, "reasons": sorted(set(reasons)),
                                      "listings": [(r["source"], r["raw"].get("form"), r["raw"].get("filingDate"))
                                                   for r in recs]})
        elif decisions == {True}:
            out["members"].append(acc)
        else:
            out["non_members"].append(acc)
    return out


# ---------------------------------------------------------------------------------------------------------------
# Reuse (R1): unchanged from revision 1.
def verify_reuse(manifest_path, frozen_manifest_sha256, frozen_entries, root):
    out = {}

    def refuse(reason):
        return {"state": "REUSE_REFUSED", "reason": reason, "body": None}

    try:
        with open(manifest_path, "rb") as f:
            mbytes = f.read()
    except OSError:
        return {fe["url"]: refuse("MANIFEST_MISSING") for fe in frozen_entries}
    if sha256_bytes(mbytes) != frozen_manifest_sha256:
        return {fe["url"]: refuse("MANIFEST_HASH_MISMATCH") for fe in frozen_entries}
    try:
        entries = json.loads(mbytes)["entries"]
    except (ValueError, KeyError, TypeError):
        return {fe["url"]: refuse("MANIFEST_UNPARSEABLE") for fe in frozen_entries}
    root_abs = os.path.realpath(root)
    for fe in frozen_entries:
        same_url = [e for e in entries if isinstance(e, dict) and e.get("url") == fe["url"]]
        if len(same_url) != 1 or same_url[0] != fe:
            out[fe["url"]] = refuse("ENTRY_MISMATCH")
            continue
        sha, path, status = fe.get("sha256"), fe.get("local_path"), fe.get("http_status")
        if sha is not None or path is not None:
            if sha is None or path is None:
                out[fe["url"]] = refuse("BODY_RECORD_INCOMPLETE")
                continue
            full = os.path.realpath(os.path.join(root_abs, path))
            if os.path.isabs(path) or not full.startswith(root_abs + os.sep):
                out[fe["url"]] = refuse("PATH_OUTSIDE_ROOT")
                continue
            if not os.path.isfile(full):
                out[fe["url"]] = refuse("MISSING_FILE")
                continue
            with open(full, "rb") as f:
                body = f.read()
            if sha256_bytes(body) != sha:
                out[fe["url"]] = refuse("HASH_MISMATCH")
                continue
            if status != 200:
                out[fe["url"]] = {"state": "UNAVAILABLE", "reason": f"REUSED_HTTP_{status}", "body": None}
            else:
                out[fe["url"]] = {"state": "REUSED_BODY", "reason": None, "body": body}
        elif status == 200:
            out[fe["url"]] = refuse("BODY_RECORD_INCOMPLETE")
        elif status == 404 and fe.get("kind") == "companyconcept":
            out[fe["url"]] = {"state": "NO_SUCH_CONCEPT", "reason": "REUSED_404_NO_BODY", "body": None}
        else:
            out[fe["url"]] = {"state": "UNAVAILABLE", "reason": f"REUSED_HTTP_{status}_NO_BODY", "body": None}
    return out


# ---------------------------------------------------------------------------------------------------------------
class Interrupted(Exception):
    pass


class CleanStop(Exception):
    pass


class RawStore:
    def __init__(self):
        self.files = {}

    def put(self, url, body):
        name = f"{sha256_bytes(body)[:16]}_{url.rsplit('/', 1)[-1]}"
        if name in self.files and self.files[name] != body:
            raise RuntimeError(f"refusing to overwrite raw file {name}")
        self.files[name] = body
        return name


def accounting(entries, session):
    """Repair 3: an attempt with no end, or with unknown bytes, is unknown in every session, the current one
    included. Known totals carry forward; unknowns are reported, never approximated."""
    acct = {"attempts": {}, "case_requests": {}, "aggregate_requests": 0, "case_bytes": {}, "aggregate_bytes": 0,
            "unknown_bytes": [], "unknown_elapsed": [], "closed_elapsed": 0.0, "final": {}, "current_start": None}
    ends = {(e["session"], e["url"], e["attempt"]): e for e in entries if e["type"] == "attempt_end"}
    starts = {e["session"]: e for e in entries if e["type"] == "session_start"}
    stops = {e["session"]: e for e in entries if e["type"] == "session_stop"}
    for e in entries:
        if e["type"] == "attempt_start":
            acct["attempts"][e["url"]] = acct["attempts"].get(e["url"], 0) + 1
            acct["case_requests"][e["case"]] = acct["case_requests"].get(e["case"], 0) + 1
            acct["aggregate_requests"] += 1
            end = ends.get((e["session"], e["url"], e["attempt"]))
            if end is None or end.get("bytes") is None:
                acct["unknown_bytes"].append(f"{e['url']} attempt {e['attempt']} (session {e['session']})")
            else:
                acct["case_bytes"][e["case"]] = acct["case_bytes"].get(e["case"], 0) + end["bytes"]
                acct["aggregate_bytes"] += end["bytes"]
        elif e["type"] == "item_state":
            acct["final"][e["url"]] = e["state"]
    for s, st in starts.items():
        if s == session:
            acct["current_start"] = st["t"]
        elif s in stops:
            acct["closed_elapsed"] += stops[s]["t"] - st["t"]
        else:
            acct["unknown_elapsed"].append(f"session {s}: no session_stop")
    return acct


def frozen_plan(ledger, case, step):
    """Repair 2: the first plan recorded for (case, step) in any session; later sessions reuse it."""
    for e in ledger:
        if e["type"] == "plan" and e["case"] == case and e["step"] == step:
            return e
    return None


def carried_dispatch_time(ledger, session):
    """R3-2: the latest request dispatch recorded in the ledger by any earlier session (any URL), or None. All
    sessions in one ledger run under one authorization in this harness; a new authorization is not implemented."""
    ts = [e["t"] for e in ledger if e["type"] == "attempt_start" and e["session"] != session]
    return max(ts) if ts else None


def plan_step2(q, step1_plan, cap, handled=()):
    """Repair 1/2: step-2 candidates are the Q(W) pages outside the step-1 plan, in protocol order, whatever their
    delivery route or attempt history. The first `cap` form the plan; the rest are CAP. `handled` (pages already
    reused or attempted) is accepted but deliberately unused: delivery route and history must not change the plan.
    Revision 1 removed such pages, which is what dropped reused and prior-session evidence."""
    candidates = [n for n in q if n not in step1_plan]
    return candidates[:cap], candidates[cap:]


class Transport:
    """Synthetic only (unchanged from revision 1)."""

    def __init__(self, specs, latency=0.05):
        self.specs, self.latency, self.calls = specs, latency, {}

    def get(self, url):
        n = self.calls.get(url, 0)
        self.calls[url] = n + 1
        seq = self.specs.get(url, [(404, b"")])
        r = seq[min(n, len(seq) - 1)]
        lat = self.latency(url) if callable(self.latency) else self.latency
        return r, lat


# ---------------------------------------------------------------------------------------------------------------
class Run:
    """One session over all cases, phase by phase in census order: M1a, M2 pass 1, M1b, M2 pass 2 (final)."""

    def __init__(self, cases, transport, ledger, store, *, session, authorization="AUTH-SYNTHETIC", t0=0.0,
                 config=None, reuse=None, stop_after_requests=None):
        self.cases, self.transport, self.ledger, self.store = cases, transport, ledger, store
        self.session, self.authorization, self.now = session, authorization, t0
        self.cfg = dict(D6_CONFIG, **(config or {}))
        self.reuse = reuse or {}
        self.stop_after = stop_after_requests
        self.session_requests = 0
        self.last_start = None
        self.meta, self.results = {}, {}
        self.status = None
        self.raw_names = {}

    def log(self, type_, **kw):
        self.ledger.append(dict(type=type_, session=self.session, t=round(self.now, 6), **kw))

    def acct(self):
        return accounting(self.ledger, self.session)

    def blocked(self, case):
        a, c = self.acct(), self.cfg
        if a["unknown_bytes"] or a["unknown_elapsed"]:
            return "STOPPED: ACCOUNTING_UNKNOWN"
        if a["case_requests"].get(case, 0) >= c["per_case_requests"]:
            return "LIMIT: PER_CASE_REQUESTS"
        if a["aggregate_requests"] >= c["aggregate_requests"]:
            return "LIMIT: AGGREGATE_REQUESTS"
        if a["case_bytes"].get(case, 0) >= c["case_bytes"]:
            return "LIMIT: CASE_BYTES"
        if a["aggregate_bytes"] >= c["aggregate_bytes"]:
            return "LIMIT: AGGREGATE_BYTES"
        if a["closed_elapsed"] + (self.now - a["current_start"]) >= c["elapsed_seconds"]:
            return "LIMIT: ELAPSED"
        return None

    def final(self, case, url, state):
        self.log("item_state", case=case, url=url, state=state)
        return state

    # -- acquisition only: returns (state, body, route); never parses, never falls back from reuse
    def acquire(self, case, url, kind):
        if url in self.reuse:
            r = self.reuse[url]
            self.log("reused", case=case, url=url, state=r["state"], reason=r["reason"])
            return ("BODY" if r["state"] == "REUSED_BODY" else r["state"]), r["body"], "REUSED"
        prior = self.acct()
        if url in prior["final"]:
            st = prior["final"][url]
            body = self.store.files.get(self.raw_names.get(url)) if url in self.raw_names else None
            if st in BODY_STATES and body is None:
                return "RAW_BODY_MISSING", None, "PRIOR_SESSION"
            return st, body, "PRIOR_SESSION"
        stored = any(e["type"] == "attempt_end" and e["url"] == url and e["outcome"] == "ok" for e in self.ledger)
        if stored and url in self.raw_names:
            return "BODY", self.store.files[self.raw_names[url]], "STORED_UNSETTLED"
        while True:
            done = self.acct()["attempts"].get(url, 0)
            if done >= self.cfg["max_attempts"]:
                return self.final(case, url, "UNAVAILABLE"), None, "FRESH"
            why = self.blocked(case)
            if why:
                self.log("not_attempted", case=case, url=url, reason=why)
                return why, None, None
            if self.stop_after is not None and self.session_requests >= self.stop_after:
                raise CleanStop()
            if done:
                ends = [e["t"] for e in self.ledger if e["type"] == "attempt_end" and e["url"] == url]
                last_end = max(ends) if ends else self.now
                self.now = max(self.now, last_end + self.cfg["backoff"][min(done, len(self.cfg["backoff"])) - 1])
            if self.last_start is not None and self.now - self.last_start < self.cfg["min_interval"]:
                self.now = self.last_start + self.cfg["min_interval"]
            if RECHECK_BEFORE_DISPATCH:                  # repair 3: after pacing and backoff, before dispatch
                why = self.blocked(case)
                if why:
                    self.log("not_attempted", case=case, url=url, reason=why)
                    return why, None, None
            self.last_start = self.now
            attempt = done + 1
            self.log("attempt_start", case=case, url=url, attempt=attempt)
            self.session_requests += 1
            resp, latency = self.transport.get(url)
            if resp == "interrupt":
                raise Interrupted()
            self.now += min(latency, self.cfg["timeout"])
            outcome, body = (resp, b"") if resp in RETRYABLE else resp
            raw = self.store.put(url, body) if outcome == "ok" else None
            self.log("attempt_end", case=case, url=url, attempt=attempt, outcome=str(outcome), bytes=len(body),
                     sha256=sha256_bytes(body), raw=raw)
            if outcome == "ok":
                self.raw_names[url] = raw
                return "BODY", body, "FRESH"
            if outcome == 404 and kind == "concept":
                return self.final(case, url, "NO_SUCH_CONCEPT"), None, "FRESH"
            retryable = outcome in RETRYABLE or (isinstance(outcome, int) and (outcome == 429 or 500 <= outcome < 600))
            if not retryable or attempt >= self.cfg["max_attempts"]:
                return self.final(case, url, "UNAVAILABLE"), None, "FRESH"

    # -- acquisition, then parsing; the parsed state is recorded once, for fresh or stored bodies
    def obtain(self, case, url, kind, parser):
        st, body, route = self.acquire(case, url, kind)
        if body is None or st not in BODY_STATES:
            return st, None, None, route
        pstate, payload, reason = parser(body)
        if route in ("FRESH", "STORED_UNSETTLED"):
            self.final(case, url, pstate)
        elif route == "PRIOR_SESSION" and pstate != st:
            return "PARSE_STATE_MISMATCH", None, f"recorded {st}, re-parsed {pstate}", route
        return pstate, payload, reason, route

    # -- phases
    def plan(self, case, step, computed, w=None):
        frozen = frozen_plan(self.ledger, case, step)
        if frozen is None:
            self.log("plan", case=case, step=step, pages=computed[0], cap=computed[1], W=w)
            return computed[0], computed[1], None
        note = None
        if (frozen["pages"], frozen["cap"], frozen["W"]) != (computed[0], computed[1], w):
            note = f"PLAN_MISMATCH {step}: frozen plan kept"
        return frozen["pages"], frozen["cap"], note

    def m1a(self, case):
        name, cik = case["name"], case["cik"]
        m = {"pages": {}, "page_state": {}, "page_route": {}, "page_reason": {}, "unusable": [], "notes": [],
             "order": [], "listings": [], "recent_state": None, "recent_reason": None, "recent_route": None,
             "step1": [], "step1_cap": [], "step2": [], "step2_cap": [], "plan_notes": []}
        self.meta[name] = m
        st, payload, reason, route = self.obtain(name, submissions_url(cik), "submissions",
                                                 lambda b: parse_submissions(b, cik))
        m["recent_state"], m["recent_reason"], m["recent_route"] = st, reason, route
        if st != "PARSED":
            return
        rows, files = payload
        m["listings"] += [validate_listing("recent", i, r) for i, r in enumerate(rows)]
        pages, unusable, notes = r3.classify_descriptors(files)
        m["pages"], m["unusable"], m["notes"] = pages, unusable, notes
        m["order"] = r3.page_order(list(pages.values()))
        in_window = [p["name"] for p in m["order"] if p["range"] is None
                     or r3.overlaps(p["range"][0], p["range"][1], STEP1_FROM, T_DATE)]
        cap = self.cfg["step1_cap"]
        m["step1"], m["step1_cap"], note = self.plan(name, "step1", (in_window[:cap], in_window[cap:]))
        if note:
            m["plan_notes"].append(note)
        for n in m["step1_cap"]:
            m["page_state"][n] = "CAP"
        for n in m["step1"]:
            self.page(case, m, n)

    def page(self, case, m, name):
        st, rows, reason, route = self.obtain(case["name"], page_url(name), "page", parse_page)
        m["page_state"][name], m["page_route"][name], m["page_reason"][name] = st, route, reason
        if st == "PARSED":
            m["listings"] += [validate_listing(name, i, r) for i, r in enumerate(rows)]

    def m2(self, case, label):
        name, cik = case["name"], case["cik"]
        res = self.results.setdefault(name, {})
        if "raw_rows" not in res:
            raw_rows, states, defects, routes = [], {}, {}, {}
            for concept in CONCEPTS:
                parser = (lambda b, c=concept: (lambda rows, d: ("PARSED", rows, None) if rows is not None
                                                else ("UNPARSEABLE", None, d))(*parse_concept(b, cik, c)))
                st, rows, reason, route = self.obtain(name, concept_url(cik, concept), "concept", parser)
                states[concept[1]], routes[concept[1]] = st, route
                if reason:
                    defects[concept[1]] = reason
                if st == "PARSED":
                    raw_rows += rows
            res.update(raw_rows=raw_rows, concept_states=states, concept_defects=defects, concept_routes=routes)
        rows = classify_rows(res["raw_rows"], self.meta[name]["listings"])
        res[label] = select(res["concept_states"], rows)
        res[label + "_rows"] = rows

    def m1b(self, case):
        name, m, res = case["name"], self.meta[case["name"]], self.results[case["name"]]
        p1 = res["pass1"]
        w = p1["E"] if p1["outcome"] == "E_SELECTED" else p1["candidate"]
        res["W"] = w
        if w is None:
            res["step2"] = "NOT_ASSESSED_PREREQUISITE: NO_WINDOW"
            return
        if m["recent_state"] != "PARSED":
            res["step2"] = f"NOT_ASSESSED_PREREQUISITE: RECENT_BLOCK_{m['recent_state']}"
            return
        w_date = dt.date.fromisoformat(w)
        q = [p["name"] for p in m["order"] if p["range"] is None
             or r3.overlaps(p["range"][0], p["range"][1], w_date, T_DATE)]
        attempts = self.acct()["attempts"]
        handled = {n for n in q if page_url(n) in self.reuse or attempts.get(page_url(n))}
        m["step2"], m["step2_cap"], note = self.plan(
            name, "step2", plan_step2(q, m["step1"], self.cfg["step2_cap"], handled), w)
        if note:
            m["plan_notes"].append(note)
        for n in m["step2_cap"]:
            m["page_state"][n] = "CAP"
        for n in m["step2"]:
            self.page(case, m, n)
        res["step2"] = "RUN"

    def notion_a(self, m, anchor):
        if m["recent_state"] != "PARSED":
            return {"outcome": "INCOMPLETE", "reasons": [f"RECENT_BLOCK:{m['recent_state']}"], "window": anchor}
        a = dt.date.fromisoformat(anchor)
        q = [p["name"] for p in m["order"] if p["range"] is None or r3.overlaps(p["range"][0], p["range"][1], a, T_DATE)]
        reasons = [f"{m['page_state'].get(n) or 'NOT_ATTEMPTED'}:{n}" for n in q if m["page_state"].get(n) != "PARSED"]
        reasons += [f"DESCRIPTOR_UNUSABLE:{u['id']}" for u in m["unusable"]
                    if u["range"] is None or r3.overlaps(u["range"][0], u["range"][1], a, T_DATE)]
        return {"outcome": "COMPLETE" if not reasons else "INCOMPLETE", "reasons": reasons, "window": anchor,
                "required_pages": q}

    def bindings(self, m):
        docs = {}
        for rec in m["listings"]:
            if rec["acc"] is not None:
                d = rec["raw"].get("primaryDocument")
                docs.setdefault(rec["acc"], set()).add(d if isinstance(d, str) else f"MALFORMED:{json.dumps(d)}")
        return {a: sorted(d) for a, d in sorted(docs.items()) if len(d) > 1}

    def finish(self, case):
        name, m, res = case["name"], self.meta[case["name"]], self.results[case["name"]]
        fin = finalize(res["pass1"], res["pass2"], res["W"])
        res["final"] = fin
        res["listing_limitations"] = [(r["source"], r["index"], r["reasons"]) for r in m["listings"] if r["reasons"]]
        if fin["outcome"] == "E_SELECTED":
            res["notion_a"] = self.notion_a(m, fin["E"])
            mem = us_membership(m["listings"], fin["E"])
            res["membership"] = mem
            res["U_s"], res["listing_conflicts"] = mem["members"], mem["listing_conflicts"]
            why = []
            if res["notion_a"]["outcome"] != "COMPLETE":
                why.append("ENUMERATION_INCOMPLETE")
            if mem["unresolved"]:
                why.append(f"UNRESOLVED_MEMBERSHIP:{len(mem['unresolved'])}")
            if mem["unidentified"]:
                why.append(f"UNIDENTIFIED_LISTINGS:{len(mem['unidentified'])}")
            res["U_s_determination"] = ("COMPLETE", []) if not why else ("INCOMPLETE", why)
            res["validation"] = dict(VALIDATION_VR0)
            res["FILED_ONLY_support"] = any(r["basis"] == "FILED_ONLY" for r in res["pass2_rows"]
                                            if r["primary"] == "CANDIDATE_SUPPORT" and r["end"] == fin["E"])
        else:
            if res["W"] is not None and res.get("step2") == "RUN":
                res["notion_a"] = dict(self.notion_a(m, res["W"]), label="PROVISIONAL_WINDOW_ONLY")
            else:
                res["notion_a"] = {"outcome": "NOT_ASSESSED_PREREQUISITE",
                                   "reasons": ["NO_WINDOW" if res["W"] is None else res.get("step2")]}
            res["U_s"] = "NOT_ASSESSED_PREREQUISITE: " + ("SELECTION_UNRESOLVED"
                                                          if fin["outcome"] == "SELECTION_UNRESOLVED"
                                                          else "NO_VISIBLE_ANNUAL_REVENUE")
            res["U_s_determination"] = ("NOT_ASSESSED_PREREQUISITE", [])
            res["validation"] = {"all": "NOT_ASSESSED_PREREQUISITE", "snapshot": "not validated"}
        res["binding_conflicts"] = self.bindings(m)
        res["K"] = "GAP: K_COVERAGE_UNESTABLISHED"

    def run(self):
        for e in self.ledger:
            if e["type"] == "attempt_end" and e.get("raw"):
                self.raw_names[e["url"]] = e["raw"]
        self.last_start = carried_dispatch_time(self.ledger, self.session)      # R3-2
        self.log("session_start", authorization=self.authorization, carried_dispatch=self.last_start)
        try:
            for case in self.cases:
                self.m1a(case)
            for case in self.cases:
                self.m2(case, "pass1")
            for case in self.cases:
                self.m1b(case)
            for case in self.cases:
                self.m2(case, "pass2")
                self.finish(case)
            self.log("session_stop")
            self.status = "COMPLETED"
        except CleanStop:
            self.log("session_stop")
            self.status = "STOPPED_CLEANLY"
        except Interrupted:
            self.status = "INTERRUPTED"
        return self


# ---------------------------------------------------------------------------------------------------------------
def report_support(res, m):
    """Owner disposition 2026-11-01: when E rests on FILED_ONLY support, show it, and show when no listing
    cross-check was possible because the submissions record is unusable. Bounded selection only: it establishes
    neither metadata completeness nor a validated snapshot."""
    if res["final"]["outcome"] != "E_SELECTED":
        return []
    bases = sorted({r["basis"] for r in res["pass2_rows"]
                    if r["primary"] == "CANDIDATE_SUPPORT" and r["end"] == res["final"]["E"]})
    line = f"    selection support at E: bases {bases}"
    if m["recent_state"] != "PARSED":
        line += (f"; NO LISTING CROSS-CHECK: submissions record {m['recent_state']}"
                 + (f" ({m['recent_reason']})" if m["recent_reason"] else "")
                 + "; bounded slice selection only: establishes neither metadata completeness nor a validated "
                   "snapshot")
    return [line]


def report_membership(res):
    """Repair 5: known members, determined non-members, unresolved membership with its listings and reasons, and
    unidentified listings, each shown; U_s determination is reported apart from metadata completeness."""
    if isinstance(res["U_s"], str):
        return [f"    U_s: {res['U_s']}"]
    mem = res["membership"]
    lines = [f"    U_s known members: {len(mem['members'])} {mem['members']}; determined outside U_s by their own "
             f"listings: {len(mem['non_members'])}; U_s determination: {res['U_s_determination'][0]} "
             f"{res['U_s_determination'][1]}; listing conflicts {mem['listing_conflicts']}"]
    for u in mem["unresolved"]:
        lines.append(f"    U_s membership UNRESOLVED {u['acc']}: {u['reasons']}; listings {u['listings']}")
    for u in mem["unidentified"]:
        lines.append(f"    unidentified listing {u['source']}[{u['index']}]: {u['reasons']}; raw {u['raw']}")
    return lines


def report(run):
    """Deterministic per-case report. Never states eligibility, classification, PASS/FAIL or absence."""
    a = run.acct()
    lines = [f"session {run.session}: {run.status}; requests this ledger: {a['aggregate_requests']}; "
             f"bytes known: {a['aggregate_bytes']}"
             + (f"; UNKNOWN bytes: {len(a['unknown_bytes'])}" if a["unknown_bytes"] else "")
             + (f"; UNKNOWN elapsed: {len(a['unknown_elapsed'])}" if a["unknown_elapsed"] else "")]
    for case in run.cases:
        res, m = run.results.get(case["name"]), run.meta.get(case["name"])
        if not res or "final" not in res:
            lines.append(f"  {case['name']}: unfinished in this session")
            continue
        fin = res["final"]
        sel = f"E_SELECTED {fin['E']} ({fin['label']})"
        if fin["outcome"] == "SELECTION_UNRESOLVED":
            sel = f"GAP: SELECTION_UNRESOLVED ({fin['label']}); provisional candidate {fin['candidate']}"
        elif fin["outcome"] == "NO_VISIBLE_ANNUAL_REVENUE":
            sel = "GAP: NO_VISIBLE_ANNUAL_REVENUE"
        lines.append(f"  {case['name']}: census E {case.get('census_E', 'n/a')} (disclosure only) | final: {sel}")
        lines.append(f"    pass1 {res['pass1']['outcome']} {res['pass1']['E'] or res['pass1']['candidate']}; "
                     f"W {res['W']}; pass2 {res['pass2']['outcome']}; concepts {res['concept_states']}")
        lines.append(f"    submissions record: {m['recent_state']}"
                     + (f" ({m['recent_reason']})" if m["recent_reason"] else "")
                     + f"; plan step 1 {len(m['step1'])} pages, capped {m['step1_cap']}; step 2 {m['step2']}, "
                       f"capped {m['step2_cap']}" + (f"; {m['plan_notes']}" if m["plan_notes"] else ""))
        lines.append(f"    notion (a) metadata enumeration: {res['notion_a']['outcome']} "
                     f"{res['notion_a'].get('label', '')} {res['notion_a']['reasons']}")
        blockers = sorted(r["id"] for r in res["pass2_rows"] if r["primary"] == "POTENTIAL_BLOCKER")
        lines.append(f"    support basis FILED_ONLY: {bool(res.get('FILED_ONLY_support'))}; blockers {blockers}; "
                     f"competing primary-document bindings {res['binding_conflicts']}; listing limitations "
                     f"{len(res['listing_limitations'])}")
        lines += report_support(res, m)
        lines += report_membership(res)
        lines.append(f"    K(E, T): {res['K']}; validation: {res['validation']}")
    return lines
