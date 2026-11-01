"""Comparison metadata and snapshot slice: offline research harness (synthetic preparation only).

Implements the corrected design of docs/COMPARISON_METADATA_SNAPSHOT_SLICE_PROPOSAL.md (Revision 3, owner decisions
D1-D6, D8, D9 of 2026-10-31): SN-C selection over raw companyconcept rows (A1 upper bound only, VR-0), the two-pass
M1a -> M2 -> M1b reconciliation, the protocol §6.1 metadata algorithm with the slice's step-1 cap, a ledger with
caps, limits, thresholds and fail-closed resumption, and frozen R1 reuse verification.

This module performs no network access: it has no transport of its own and is driven only by a caller-supplied
transport. Preparation runs it against synthetic transports (checks.py). Collection (D10) and any analysis of real
issuer facts, including reused responses, are NOT authorized. Research only: no canonical store, production record or
schema is written.
"""
import datetime as dt
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))

# Pinned existing pure helpers (sha256 of each source file at the preregistered commit). A mismatch is refused.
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
import workflow_r3 as r3  # noqa: E402  (pure metadata helpers: parse_recent, parse_page, classify_descriptors, ...)

# ---------------------------------------------------------------------------------------------------------------
# Fixed study parameters (proposal §3, §5; D3, D4, D6).
T = dt.datetime(2026, 10, 1, tzinfo=dt.timezone.utc)
T_DATE = T.date()
STEP1_FROM = T_DATE - dt.timedelta(days=730)
UB_TZ = dt.timezone(dt.timedelta(hours=-5))
CONCEPTS = (("us-gaap", "Revenues"), ("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax"))
assert CONCEPTS == tuple(ENGINE_REVENUE_CONCEPTS), "pinned concept list differs from the engine's"
assert DURATION_CLASSIFICATION_RULE_VERSION == "2"

# The originating s0b3 manifest (R1, D5). Only its file hash is checked here; its entries are not read.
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
FINAL_STATES = {"PARSED", "NO_SUCH_CONCEPT", "UNAVAILABLE", "UNPARSEABLE", "REUSE_REFUSED"}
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
# Availability: A1, upper bound only. No earliest bound exists, so nothing is ever "published after T".
def upper_bound(d):
    return dt.datetime(d.year, d.month, d.day, 23, 59, 59, tzinfo=UB_TZ)


def availability(filed_dates, listing_dates):
    """filed_dates / listing_dates: sets of parsed dates for one accession (or one accession-less row)."""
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


def accession_evidence(raw_rows, listings):
    """raw_rows: [(row_id, fact)]; listings: [(source, listing_row)]. -> accn -> (filed set, listing set)."""
    ev = {}
    for _, fact in raw_rows:
        accn = fact.get("accn")
        if isinstance(accn, str) and accn:
            d = r3.parse_date(fact.get("filed"))
            entry = ev.setdefault(accn, (set(), set()))
            if d:
                entry[0].add(d)
    for _, row in listings:
        accn = row.get("accessionNumber")
        if isinstance(accn, str) and accn in ev:
            d = r3.parse_date(row.get("filingDate"))
            if d:
                ev[accn][1].add(d)
    return ev


# ---------------------------------------------------------------------------------------------------------------
# Row classification (proposal §3.3): duration status first; every other defect kept as a reason.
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
        avail = availability(*ev.get(accn, (set(), set())))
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
    """-> (rows [(row_id, fact)], None) or (None, defect). Not the expected shape is UNPARSEABLE (never retried)."""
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


# ---------------------------------------------------------------------------------------------------------------
# Selection (proposal §3.3) and the final rule (§3.4).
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
# Reuse (R1, proposal §5.4): a frozen manifest hash and frozen exact entries. No substitution after a failure.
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
# Ledger, raw store and fail-closed accounting (proposal §5.5).
class Interrupted(Exception):
    """Simulates the process dying while an attempt is in flight: no attempt_end and no session_stop."""


class CleanStop(Exception):
    pass


class RawStore:
    """Write-once, content-addressed names. A different body under an existing name is refused."""

    def __init__(self):
        self.files = {}

    def put(self, url, body):
        name = f"{sha256_bytes(body)[:16]}_{url.rsplit('/', 1)[-1]}"
        if name in self.files and self.files[name] != body:
            raise RuntimeError(f"refusing to overwrite raw file {name}")
        self.files[name] = body
        return name


def accounting(entries, session):
    """Totals from the ledger only. Known totals carry forward; unknowns are reported, never approximated."""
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
                if e["session"] != session:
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


class Transport:
    """Synthetic only. specs: url -> list of per-attempt responses: ('ok', body) | (status, body) | 'timeout' |
    'connection' | 'interrupt'. The last response repeats. Unknown URLs answer 404."""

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
        self.bodies = {}
        self.state = {}         # url -> state for this session's view
        self.meta, self.results = {}, {}
        self.status = None

    # -- ledger helpers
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
        self.state[url] = state
        self.log("item_state", case=case, url=url, state=state)
        return state

    # -- one item, with retries; never falls back from reuse to transport
    def fetch(self, case, url, kind):
        if url in self.reuse:
            r = self.reuse[url]
            state = {"REUSED_BODY": "BODY"}.get(r["state"], r["state"])
            self.log("reused", case=case, url=url, state=r["state"], reason=r["reason"])
            if r["state"] == "REUSED_BODY":
                self.bodies[url] = r["body"]
            self.state[url] = state
            return state
        prior = self.acct()
        if url in prior["final"]:
            st = prior["final"][url]
            self.state[url] = st
            if st in ("PARSED", "UNPARSEABLE"):
                self.bodies[url] = self.store.files[self.raw_names[url]] if url in self.raw_names else None
            return st
        stored = [e for e in self.ledger if e["type"] == "attempt_end" and e["url"] == url and e["outcome"] == "ok"]
        if stored and url in self.raw_names:          # a body already stored but never settled: never re-requested
            return self._ok(case, url, self.store.files[self.raw_names[url]])
        while True:
            a = self.acct()
            done = a["attempts"].get(url, 0)
            if done >= self.cfg["max_attempts"]:
                return self.final(case, url, "UNAVAILABLE")
            why = self.blocked(case)
            if why:
                self.log("not_attempted", case=case, url=url, reason=why)
                self.state[url] = why
                return why
            if self.stop_after is not None and self.session_requests >= self.stop_after:
                raise CleanStop()
            if done:                                     # backoff from the item's last attempt, in any session
                last_end = max(e["t"] for e in self.ledger if e["type"] == "attempt_end" and e["url"] == url) \
                    if any(e["type"] == "attempt_end" and e["url"] == url for e in self.ledger) else self.now
                self.now = max(self.now, last_end + self.cfg["backoff"][min(done, len(self.cfg["backoff"])) - 1])
            if self.last_start is not None and self.now - self.last_start < self.cfg["min_interval"]:
                self.now = self.last_start + self.cfg["min_interval"]
            self.last_start = self.now
            attempt = done + 1
            self.log("attempt_start", case=case, url=url, attempt=attempt)
            self.session_requests += 1
            resp, latency = self.transport.get(url)
            if resp == "interrupt":
                raise Interrupted()
            self.now += min(latency, self.cfg["timeout"])
            if resp in RETRYABLE:
                outcome, body = resp, b""
            else:
                outcome, body = resp
            nbytes = len(body)
            raw = self.store.put(url, body) if outcome == "ok" else None
            self.log("attempt_end", case=case, url=url, attempt=attempt, outcome=str(outcome), bytes=nbytes,
                     sha256=sha256_bytes(body), raw=raw)
            if outcome == "ok":
                self.raw_names[url] = raw
                return self._ok(case, url, body)
            status = outcome
            if status == 404 and kind == "concept":
                return self.final(case, url, "NO_SUCH_CONCEPT")
            retryable = status in RETRYABLE or (isinstance(status, int) and (status == 429 or 500 <= status < 600))
            if not retryable:
                return self.final(case, url, "UNAVAILABLE")
            if attempt >= self.cfg["max_attempts"]:
                return self.final(case, url, "UNAVAILABLE")

    def _ok(self, case, url, body):
        self.bodies[url] = body
        self.state[url] = "BODY"
        return "BODY"

    def settle(self, case, url, parsed_ok):
        """Records PARSED or UNPARSEABLE for a fetched body (malformed responses are not retried)."""
        if self.state.get(url) == "BODY" and url not in self.reuse:
            return self.final(case, url, "PARSED" if parsed_ok else "UNPARSEABLE")
        if self.state.get(url) == "BODY":
            self.state[url] = "PARSED" if parsed_ok else "UNPARSEABLE"
            return self.state[url]
        return self.state.get(url)

    # -- phases
    def m1a(self, case):
        cik, m = case["cik"], {"pages": {}, "page_state": {}, "unusable": [], "notes": [], "order": [],
                               "listings": [], "recent_state": None, "step1": [], "step1_cap": [], "step2": [],
                               "step2_cap": []}
        self.meta[case["name"]] = m
        url = submissions_url(cik)
        st = self.fetch(case["name"], url, "submissions")
        parsed = r3.parse_recent(self.bodies[url]) if st == "BODY" or (st == "PARSED" and self.bodies.get(url)) \
            else None
        if st in ("BODY", "PARSED"):
            st = self.settle(case["name"], url, parsed is not None)
        m["recent_state"] = st
        if not parsed:
            return
        rows, files, _, _ = parsed
        m["listings"] += [("recent", r) for r in rows]
        pages, unusable, notes = r3.classify_descriptors(files)
        m["pages"], m["unusable"], m["notes"] = pages, unusable, notes
        m["order"] = r3.page_order(list(pages.values()))
        in_window = [p for p in m["order"] if p["range"] is None
                     or r3.overlaps(p["range"][0], p["range"][1], STEP1_FROM, T_DATE)]
        m["step1"] = [p["name"] for p in in_window[:self.cfg["step1_cap"]]]
        m["step1_cap"] = [p["name"] for p in in_window[self.cfg["step1_cap"]:]]
        for name in m["step1_cap"]:
            m["page_state"][name] = "CAP"
        for name in m["step1"]:
            self.page(case, m, name)

    def page(self, case, m, name):
        url = page_url(name)
        st = self.fetch(case["name"], url, "page")
        rows = r3.parse_page(self.bodies[url]) if st in ("BODY", "PARSED") and self.bodies.get(url) else None
        if st in ("BODY", "PARSED"):
            st = self.settle(case["name"], url, rows is not None)
        m["page_state"][name] = st
        if rows:
            m["listings"] += [(name, r) for r in rows]

    def m2(self, case, label):
        name, cik = case["name"], case["cik"]
        res = self.results.setdefault(name, {})
        if "raw_rows" not in res:
            raw_rows, states, defects = [], {}, {}
            for concept in CONCEPTS:
                url = concept_url(cik, concept)
                st = self.fetch(name, url, "concept")
                rows, defect = (parse_concept(self.bodies[url], cik, concept)
                                if st in ("BODY", "PARSED") and self.bodies.get(url) else (None, None))
                if st in ("BODY", "PARSED"):
                    st = self.settle(name, url, rows is not None)
                states[concept[1]] = st
                if defect:
                    defects[concept[1]] = defect
                if rows:
                    raw_rows += rows
            res.update(raw_rows=raw_rows, concept_states=states, concept_defects=defects)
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
        todo = [n for n in q if page_url(n) not in self.reuse and not attempts.get(page_url(n))]
        m["step2"] = todo[:self.cfg["step2_cap"]]
        m["step2_cap"] = todo[self.cfg["step2_cap"]:]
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
        """Every competing primaryDocument binding per accession, preserved; none is chosen (protocol §6.1)."""
        docs = {}
        for _, r in m["listings"]:
            docs.setdefault(r.get("accessionNumber"), set()).add(r.get("primaryDocument"))
        return {a: sorted(map(str, d)) for a, d in sorted(docs.items(), key=lambda x: str(x[0])) if len(d) > 1}

    def us_list(self, m, e):
        """Listings that disagree on filing date or form for one accession are conflicts: membership undetermined."""
        by_acc, conflicts = {}, []
        for src, r in m["listings"]:
            acc = r.get("accessionNumber")
            key = (r.get("filingDate"), r.get("form"))
            if acc in by_acc and by_acc[acc] != key:
                conflicts.append(acc)
            by_acc.setdefault(acc, key)
        members = []
        for acc, (fd, form) in sorted(by_acc.items()):
            d = r3.parse_date(fd)
            if acc in conflicts or d is None or form not in r3.FORMS:
                continue
            if upper_bound(d) <= T and d >= dt.date.fromisoformat(e):
                members.append(acc)
        return members, sorted(set(conflicts))

    def finish(self, case):
        name, m, res = case["name"], self.meta[case["name"]], self.results[case["name"]]
        fin = finalize(res["pass1"], res["pass2"], res["W"])
        res["final"] = fin
        if fin["outcome"] == "E_SELECTED":
            res["notion_a"] = self.notion_a(m, fin["E"])
            res["U_s"], res["listing_conflicts"] = self.us_list(m, fin["E"])
            res["U_s_label"] = "COMPLETE_ENUMERATION" if res["notion_a"]["outcome"] == "COMPLETE" else "PARTIAL"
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
            res["validation"] = {"all": "NOT_ASSESSED_PREREQUISITE", "snapshot": "not validated"}
        res["binding_conflicts"] = self.bindings(m)
        res["K"] = "GAP: K_COVERAGE_UNESTABLISHED"

    def run(self):
        self.raw_names = {}
        for e in self.ledger:
            if e["type"] == "attempt_end" and e.get("raw"):
                self.raw_names[e["url"]] = e["raw"]
        self.log("session_start", authorization=self.authorization)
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
def report(run):
    """Deterministic per-case report. Never states eligibility, classification, PASS/FAIL or absence."""
    a = run.acct()
    lines = [f"session {run.session}: {run.status}; requests this ledger: {a['aggregate_requests']}; "
             f"bytes known: {a['aggregate_bytes']}"
             + (f"; UNKNOWN bytes: {len(a['unknown_bytes'])}" if a["unknown_bytes"] else "")
             + (f"; UNKNOWN elapsed: {len(a['unknown_elapsed'])}" if a["unknown_elapsed"] else "")]
    for case in run.cases:
        res = run.results.get(case["name"])
        if not res or "final" not in res:
            lines.append(f"  {case['name']}: unfinished in this session")
            continue
        fin = res["final"]
        sel = fin["outcome"] if fin["outcome"] != "E_SELECTED" else f"E_SELECTED {fin['E']} ({fin['label']})"
        if fin["outcome"] == "SELECTION_UNRESOLVED":
            sel = f"GAP: SELECTION_UNRESOLVED ({fin['label']}); provisional candidate {fin['candidate']}"
        elif fin["outcome"] == "NO_VISIBLE_ANNUAL_REVENUE":
            sel = "GAP: NO_VISIBLE_ANNUAL_REVENUE"
        lines.append(f"  {case['name']}: census E {case.get('census_E', 'n/a')} (disclosure only) | final: {sel}")
        lines.append(f"    pass1 {res['pass1']['outcome']} {res['pass1']['E'] or res['pass1']['candidate']}; "
                     f"W {res['W']}; pass2 {res['pass2']['outcome']}; concepts {res['concept_states']}")
        lines.append(f"    notion (a): {res['notion_a']['outcome']} {res['notion_a'].get('label', '')} "
                     f"{res['notion_a']['reasons']}")
        blockers = sorted(r["id"] for r in res["pass2_rows"] if r["primary"] == "POTENTIAL_BLOCKER")
        lines.append(f"    support basis FILED_ONLY: {bool(res.get('FILED_ONLY_support'))}; blockers {blockers}; "
                     f"competing primary-document bindings {res['binding_conflicts']}")
        lines.append(f"    U_s: {res['U_s'] if isinstance(res['U_s'], str) else len(res['U_s'])}; "
                     f"K(E, T): {res['K']}; validation: {res['validation']}")
    return lines
