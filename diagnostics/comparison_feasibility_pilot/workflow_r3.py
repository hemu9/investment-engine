"""Comparison feasibility pilot: offline workflow diagnostic, Revision 3 (synthetic only).

Revision 3 (2026-10-25 UTC) repairs two defects reproduced against workflow_r2.py (sha256 23144891..., unchanged):
  R3-1  counterevidence on an R2 item was registered only when R2 began, so an R1 exclusion ignored counterevidence
        whose sources had already been retrieved. One identification rule now applies at every decision:
        an item's counterevidence is identified once all of that item's own source dependencies have been retrieved,
        and only then; nothing not yet retrieved is pulled forward.
  R3-2  the binding audit rejected completion even where the disputed primary document is not required by the
        accepted (narrowed) notion (b). The audit now decides independently whether the document is required; an
        undeclared (unknown) instance membership is never treated as empty, and stays blocking in the engine too.

Revision 2 header, kept:

Revision 2 (2026-10-25 UTC) repairs four defects reproduced against workflow.py (sha256 bf2266df..., kept unchanged):
  R2-A  review findings without their source documents (R2 items passed needs_source=False);
  R2-B  counterevidence considered only within one flag, not across flags and checkpoints of the same condition;
  R2-C  an accession whose listings disagree on primaryDocument was resolved by first occurrence;
  R2-D  cost: a $0 budget stopped free requests, and a request whose known cost exceeded the remainder was started.
Simulated request counts and costs are checked before each request (a hard check in the simulation). Byte and
elapsed-time limits are stop thresholds: a request in flight may overshoot them (a proposal, not an approved
budget). No spending or collection is authorized.

OFFLINE PREPARATION, not execution of phase P or of any study phase (protocol §8). Standard library only.
- Every input is synthetic: metadata, responses, clock, E outcomes, financial-condition outcomes and review outcomes
  come from fixtures.py. Nothing is collected; the network is blocked while scenarios run (run_all).
- SN-C, N2, QD-5, valuation and semantic interpretation are NOT implemented. Their outcomes are fixture inputs, and
  the scale row is recorded as OUT_OF_DIAGNOSTIC_SCOPE. Synthetic review outcomes stand in for no person.
- What it exercises: the phase sequence P(fixture), M1a, M2, M1b, M3a, R1, M3b, M4, R2; dependencies; ordering;
  the metadata algorithm (protocol §6.1, Revision 5); completeness notions (a), (b), (c); resource stops (§6.3);
  exclusion rules (§4.2) and preservation of findings (§4.3).
Run from the repository root:  python3 -I diagnostics/comparison_feasibility_pilot/workflow.py
"""
import datetime as dt
import hashlib
import json
import os
import re
import socket
import sys

T_INSTANT = dt.datetime(2026, 10, 1, tzinfo=dt.timezone.utc)      # protocol §2.2 (proposed cutoff)
T_DATE = T_INSTANT.date()
BOUND_TZ = dt.timezone(dt.timedelta(hours=-5))                      # filing-date bound, 23:59:59 at UTC-05:00
FORMS = ("10-K", "10-K/A", "10-Q", "10-Q/A")
PHASES = ("P", "M1a", "M2", "M1b", "M3a", "R1", "M3b", "M4", "R2")
ROWS = ("E_SNC", "META_A", "US_B", "K_C", "CAL_NC1", "IS9_N2", "IS11_AWARDS", "IS12C_CLASS", "IS14_SCOPE",
        "IS13CA_CANDIDATES", "IS13CD_SCALE", "PRICE_NC1", "C5_CLAIMS", "MAPPING")
PAGE_CAP = 6                                                        # protocol §6.1, step 2
MAX_ATTEMPTS = 3                                                    # protocol §6.2
NAME_RE = re.compile(r"^[A-Za-z0-9._-]+\.json$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def bound(filing_date):
    d = dt.date.fromisoformat(filing_date)
    return dt.datetime(d.year, d.month, d.day, 23, 59, 59, tzinfo=BOUND_TZ)


def visible(filing_date):
    return bound(filing_date) <= T_INSTANT


def parse_date(x):
    if not isinstance(x, str) or not DATE_RE.match(x):
        return None
    try:
        return dt.date.fromisoformat(x)
    except ValueError:
        return None


def overlaps(lo, hi, a, b):
    return lo <= b and hi >= a


# ----------------------------------------------------------------------------------------------------------------
# Simulated environment: clock, transport and resource limits (protocol §6.2-§6.3).
class Clock:
    def __init__(self):
        self.now = 0.0


class Transport:
    """Responses are per-attempt specs from the fixture: 'ok', 'unparseable', or an error code such as '503'."""

    def __init__(self, specs, bodies):
        self.specs, self.bodies, self.calls = specs, bodies, {}

    def get(self, url):
        n = self.calls.get(url, 0)
        self.calls[url] = n + 1
        seq = self.specs.get(url, ["ok"])
        spec = seq[min(n, len(seq) - 1)]
        if spec == "ok":
            return "ok", self.bodies.get(url, f"SYNTHETIC {url}".encode())
        if spec == "unparseable":
            return "ok", b"{synthetic unparseable body"
        return spec, b""


class Resources:
    """Counts every attempt (retries included). A limit stops work only when a further request is needed and the
    count has already reached it; finishing exactly at a limit is success (protocol §6.3, Revision 5)."""

    def __init__(self, limits, clock):
        self.l, self.clock = limits, clock
        self.case_req, self.src_req, self.src_bytes, self.src_elapsed = {}, {}, {}, {}
        self.agg_req, self.agg_bytes, self.agg_cost = 0, 0, 0.0
        self.stopped = {}                                            # scope -> first stop description
        self.rev_case, self.rev_total = {}, {}

    def blocked(self, source, case, cost):
        """cost: the known cost of this attempt, or None when unknown (R2-D)."""
        lim = self.l
        cap = lim.get("aggregate_cost") or 0.0                       # no authorized amount means $0
        if cost is None:
            self.stopped.setdefault(("aggregate", "cost"), f"cost unknown at t={self.clock.now:g}")
            return "cost-unknown"
        if cost > 0 and self.agg_cost + cost > cap + 1e-12:
            self.stopped.setdefault(("aggregate", "cost"), f"known cost exceeds remainder at t={self.clock.now:g}")
            return "cost"
        checks = [
            (("case", case, source), self.case_req.get((case, source), 0), lim["per_case"].get(source)),
            (("source", source), self.src_req.get(source, 0), lim["source_requests"].get(source)),
            (("source", source), self.src_bytes.get(source, 0), lim["source_bytes"].get(source)),
            (("source", source), self.src_elapsed.get(source, 0.0), lim["source_elapsed"].get(source)),
            (("aggregate",), self.agg_req, lim.get("aggregate_requests")),
            (("aggregate",), self.agg_bytes, lim.get("aggregate_bytes")),
            (("aggregate",), self.clock.now, lim.get("aggregate_elapsed")),
        ]
        for scope, used, cap in checks:
            if cap is not None and used >= cap:
                kind = {"case": "per-case", "source": "source-wide", "aggregate": "aggregate"}[scope[0]]
                self.stopped.setdefault(scope, f"{kind} limit at t={self.clock.now:g}")
                return kind
        return None

    def charge(self, source, case, nbytes, latency, cost):
        self.case_req[(case, source)] = self.case_req.get((case, source), 0) + 1
        self.src_req[source] = self.src_req.get(source, 0) + 1
        self.src_bytes[source] = self.src_bytes.get(source, 0) + nbytes
        self.src_elapsed[source] = self.src_elapsed.get(source, 0.0) + latency
        self.agg_req += 1
        self.agg_bytes += nbytes
        self.agg_cost += cost
        self.clock.now += latency

    def review(self, reviewer, case, hours):
        lim = self.l
        if self.rev_case.get((reviewer, case), 0.0) + hours > lim["reviewer_case_hours"]:
            return "reviewer per-case limit"
        if self.rev_total.get(reviewer, 0.0) + hours > lim["reviewer_total_hours"]:
            return "reviewer total limit"
        self.rev_case[(reviewer, case)] = self.rev_case.get((reviewer, case), 0.0) + hours
        self.rev_total[reviewer] = self.rev_total.get(reviewer, 0.0) + hours
        return None


# ----------------------------------------------------------------------------------------------------------------
# Metadata parsing (protocol §6.1, Revision 5). The recent block is an unconditional input with no range fields.
def columns_to_rows(cols, required):
    if not isinstance(cols, dict) or any(not isinstance(cols.get(k), list) for k in required):
        return None
    n = len(cols["accessionNumber"])
    if any(len(cols[k]) != n for k in required):
        return None
    return [{k: cols[k][i] for k in required} for i in range(n)]


LISTING_KEYS = ("accessionNumber", "filingDate", "reportDate", "form", "primaryDocument")


def parse_recent(body):
    """-> (rows, descriptors) or None when unparseable. A record without filings.files is unparseable: the archive
    pages it would list cannot be known."""
    try:
        doc = json.loads(body.decode("utf-8"))
        recent, files = doc["filings"]["recent"], doc["filings"]["files"]
    except (ValueError, KeyError, TypeError, UnicodeDecodeError):
        return None
    rows = columns_to_rows(recent, LISTING_KEYS)
    if rows is None or not isinstance(files, list):
        return None
    return rows, files, doc.get("sic"), doc.get("tickers")


def parse_page(body):
    try:
        return columns_to_rows(json.loads(body.decode("utf-8")), LISTING_KEYS)
    except (ValueError, UnicodeDecodeError):
        return None


def classify_descriptors(files):
    """Usable names are retrieved; unusable descriptors are reported by position (files[i]) and never invented.
    A missing, malformed or inverted range is 'unknown' and conservatively required. Duplicate names are one page;
    differing ranges for one name are a recorded conflict and make that page's range unknown."""
    pages, unusable, notes = {}, [], []
    for i, d in enumerate(files):
        name = d.get("name") if isinstance(d, dict) else None
        lo = parse_date(d.get("filingFrom")) if isinstance(d, dict) else None
        hi = parse_date(d.get("filingTo")) if isinstance(d, dict) else None
        rng = (lo, hi) if lo and hi and lo <= hi else None
        if not isinstance(name, str) or not NAME_RE.match(name):
            unusable.append({"id": f"files[{i}]", "range": rng})
            continue
        if name in pages:
            if pages[name]["range"] != rng:
                notes.append(f"DESCRIPTOR_CONFLICT {name}: ranges differ; range treated as unknown")
                pages[name]["range"] = None
            continue
        pages[name] = {"name": name, "range": rng}
    return pages, unusable, notes


def page_order(pages):
    """Valid ranges first: descending filingTo, descending filingFrom, ascending name (byte order). Then unknown
    ranges by ascending name (byte order)."""
    known = sorted((p for p in pages if p["range"]), key=lambda p: (-p["range"][1].toordinal(),
                                                                     -p["range"][0].toordinal(),
                                                                     p["name"].encode()))
    unknown = sorted((p for p in pages if not p["range"]), key=lambda p: p["name"].encode())
    return known + unknown


def review_dependencies(item):
    """R2-A. The source documents a review item depends on, derived only from the item's own definition:
    a flag on a filing needs that filing's instance and primary document; the SIC flag needs the submissions record;
    an R2 item needs its declared source filing's instance and primary document. None: no source is declared."""
    acc = item.get("acc") if "acc" in item else item.get("source_acc")
    if item.get("id") == "sic":
        return ["submissions"]
    if not acc:
        return None
    return [f"instance:{acc}", f"doc:{acc}"]


# ----------------------------------------------------------------------------------------------------------------
class Run:
    def __init__(self, scenario):
        self.s = scenario
        self.clock = Clock()
        self.res = Resources(scenario["limits"], self.clock)
        specs, bodies = {}, {}
        for case in scenario["cases"]:
            for url, spec in case.get("responses", {}).items():
                specs[url] = spec
            bodies.update(case["_bodies"])
        self.net = Transport(specs, bodies)
        self.ledger, self.evals = [], []
        self.ok_items = {"census", "preregistration"}
        self.attempted = {}                                          # item -> terminal status; never re-attempted
        self.review_log = []                                         # (case, item id, ledger position, phase)
        self.state = {}

    # -- retrieval: provenance is checked first; a request may only use what earlier retrievals provided --------
    def fetch(self, case, phase, source, item, url, derived_from):
        assert derived_from in self.ok_items, (case, item, "derived from an item not yet retrieved", derived_from)
        st = self.state[case]
        st["phases"].add(phase)
        for attempt in range(1, MAX_ATTEMPTS + 1):
            cost = self.s["cost"].get(source)                       # absent means unknown (R2-D)
            stop = self.res.blocked(source, case, cost)
            if stop:
                self.ledger.append((len(self.ledger), self.clock.now, source, case, item, attempt, f"LIMIT:{stop}", 0,
                                    0.0))
                st["unfinished"].setdefault(phase, set()).add(stop)
                self.attempted[item] = "LIMIT"
                return "LIMIT", None, stop
            latency = self.s["latency"].get(source, 1.0)
            outcome, body = self.net.get(url)
            self.res.charge(source, case, len(body), latency, cost)
            sha = hashlib.sha256(body).hexdigest()[:12] if outcome == "ok" else "-"
            self.ledger.append((len(self.ledger), self.clock.now, source, case, item, attempt, outcome, len(body), cost))
            if outcome == "ok":
                self.ok_items.add(item)
                st["hashes"][item] = sha
                self.attempted[item] = "OK"
                return "OK", body, None
        self.attempted[item] = "UNAVAILABLE"
        return "UNAVAILABLE", None, None

    # -- findings: an append-only history per row; the current category is the last entry ---------------------
    def record(self, case, row, category, detail, phase, inputs=()):
        st = self.state[case]
        complete = all(st["complete"].get(i, False) for i in inputs)
        self.evals.append((case, row, phase, tuple(inputs), complete, category))
        assert complete or category.startswith(("NOT_ASSESSED_PREREQUISITE", "GAP")), (case, row, inputs)
        st["rows"].setdefault(row, []).append((phase, category, detail))

    def current(self, case, row):
        h = self.state[case]["rows"].get(row)
        return h[-1][1] if h else None

    def stop_case(self, case, phase, reason):
        st = self.state[case]
        st["stopped"] = (phase, reason)
        st["snapshot_at_stop"] = json.dumps(st["rows"], sort_keys=True, default=str)

    # -- phases ---------------------------------------------------------------------------------------------------
    def run(self):
        cases = [c["id"] for c in self.s["cases"]]
        assert cases == sorted(cases, key=self.s["case_order"].index), "cases must follow the frozen order"
        for c in self.s["cases"]:
            self.state[c["id"]] = {"fx": c, "rows": {}, "complete": {"census": True}, "phases": {"P"},
                                   "unfinished": {}, "hashes": {}, "stopped": None, "notes": [],
                                   "meta": {"pages": {}, "reasons": {}}, "listings": {}}
        for phase in PHASES[1:]:
            for cid in cases:
                if self.state[cid]["stopped"]:
                    continue
                self.state[cid]["phases"].add(phase)
                getattr(self, "phase_" + phase)(cid)
        for cid in cases:
            self.finalize(cid)
        return self

    def phase_M1a(self, cid):
        st, fx = self.state[cid], self.state[cid]["fx"]
        url = f"sec:submissions/CIK{fx['cik']}.json"
        status, body, stop = self.fetch(cid, "M1a", "SEC", "submissions", url, "census")
        meta = st["meta"]
        if status != "OK":
            meta["recent"] = "LIMIT" if status == "LIMIT" else "UNAVAILABLE"
            return
        parsed = parse_recent(body)
        if parsed is None:
            meta["recent"] = "UNPARSEABLE"
            return
        rows, files, sic, tickers = parsed
        meta["recent"] = "PARSED"
        st["listings"]["submissions"] = rows
        pages, unusable, notes = classify_descriptors(files)
        meta.update(descriptors=pages, unusable=unusable)
        st["notes"] += notes
        st["sic"] = sic
        window = (T_DATE - dt.timedelta(days=730), T_DATE)
        step1 = [p for p in page_order(list(pages.values()))
                 if p["range"] is None or overlaps(*p["range"], *window)]
        for p in step1:
            self.get_page(cid, "M1a", p["name"])

    def get_page(self, cid, phase, name):
        st = self.state[cid]
        status, body, stop = self.fetch(cid, phase, "SEC", f"page:{name}", f"sec:submissions/{name}", "submissions")
        if status == "LIMIT":
            st["meta"]["pages"][name] = "LIMIT"
        elif status == "UNAVAILABLE":
            st["meta"]["pages"][name] = "UNAVAILABLE"
        else:
            rows = parse_page(body)
            st["meta"]["pages"][name] = "PARSED" if rows is not None else "UNPARSEABLE"
            if rows is not None:
                st["listings"][f"page:{name}"] = rows

    def phase_M2(self, cid):
        st, fx = self.state[cid], self.state[cid]["fx"]
        results = []
        for i, kind in enumerate(fx["concepts"]):
            status, _, stop = self.fetch(cid, "M2", "SEC", f"concept:{kind}:{i}",
                                         f"sec:concept/{fx['cik']}/{kind}/{i}", "census")
            results.append((kind, status, stop))
        rev_ok = all(s == "OK" for k, s, _ in results if k == "revenue")
        st["complete"]["revenue_records"] = rev_ok
        st["complete"]["debt_cash_records"] = all(s == "OK" for k, s, _ in results if k == "debt_cash")
        if not rev_ok:
            why = "BUDGET_EXHAUSTED" if any(s == "LIMIT" for k, s, _ in results if k == "revenue") \
                else "DOCUMENT_UNAVAILABLE"
            self.record(cid, "E_SNC", f"GAP: {why}", "revenue concept records incomplete; fixture E not used", "M2")
            return
        e = fx["e"]                                                  # fixture-supplied SN-C outcome
        if e["outcome"] == "SELECTED":
            st["E"] = dt.date.fromisoformat(e["E"])
            st["complete"]["E"] = True
            self.record(cid, "E_SNC", "CONSISTENT_PENDING_RECORD", f"E={e['E']} (fixture)", "M2",
                        ["revenue_records"])
        else:
            self.record(cid, "E_SNC", e["outcome"], "fixture SN-C outcome; census E never substituted", "M2",
                        ["revenue_records"])

    def phase_M1b(self, cid):
        st = self.state[cid]
        meta = st["meta"]
        if not st["complete"].get("E"):
            self.record(cid, "META_A", "NOT_ASSESSED_PREREQUISITE",
                        f"Q(E) needs E; recent block {meta.get('recent')}, step-1 pages {meta['pages']}", "M1b")
            return
        if meta.get("recent") != "PARSED":
            meta["reasons"].setdefault(meta.get("recent"), []).append("recent block")
            self.record(cid, "META_A", "GAP: ENUMERATION_INCOMPLETE", self.reason_text(meta), "M1b")
            return
        E = st["E"]
        q = [p for p in meta["descriptors"].values() if p["range"] is None or overlaps(*p["range"], E, T_DATE)]
        q_unusable = [u for u in meta["unusable"] if u["range"] is None or overlaps(*u["range"], E, T_DATE)]
        meta["Q"] = ["recent block"] + [p["name"] for p in page_order(q)] + [u["id"] for u in q_unusable]
        attempted = 0
        for p in page_order(q):
            if p["name"] in meta["pages"]:
                continue
            if attempted >= PAGE_CAP:
                meta["pages"][p["name"]] = "CAP"
                continue
            attempted += 1
            self.get_page(cid, "M1b", p["name"])
        meta["step2_attempted"] = attempted
        for p in page_order(q):
            s = meta["pages"][p["name"]]
            if s != "PARSED":
                meta["reasons"].setdefault(s, []).append(p["name"])
        for u in q_unusable:
            meta["reasons"].setdefault("DESCRIPTOR_UNUSABLE", []).append(u["id"])
        st["complete"]["meta_a"] = not meta["reasons"]
        if not meta["reasons"]:
            self.record(cid, "META_A", "COMPLETE", f"Q(E)={meta['Q']}; step 2 retrieved {attempted}", "M1b")
        else:
            self.record(cid, "META_A", "GAP: ENUMERATION_INCOMPLETE", self.reason_text(meta), "M1b")
        self.build_us(cid)

    @staticmethod
    def reason_text(meta):
        return "; ".join(f"{k}: {sorted(v)}" for k, v in sorted(meta["reasons"].items()))

    def build_us(self, cid):
        """U_s by filing date only; reportDate never filters. Repeated accessions: agreeing listings are one entry
        with every reference kept; disagreeing listings are CONFLICT, retained, and included if any qualifies."""
        st = self.state[cid]
        E = st["E"]
        seen = {}
        for src in sorted(st["listings"]):
            for r in st["listings"][src]:
                seen.setdefault(r["accessionNumber"], []).append((src, r))
        us = []
        for acc in sorted(seen):
            versions = seen[acc]
            keys = {tuple(r[k] for k in LISTING_KEYS[1:]) for _, r in versions}
            q = [(s, r) for s, r in versions
                 if r["form"] in FORMS and parse_date(r["filingDate"]) and
                 dt.date.fromisoformat(r["filingDate"]) >= E and visible(r["filingDate"])]
            if any(parse_date(r["filingDate"]) is None for _, r in versions):
                st["notes"].append(f"LISTING_DATE_MALFORMED {acc}: excluded from U_s; recorded")
            if len(keys) > 1:
                st["notes"].append(f"ACCESSION_CONFLICT {acc}: {sorted(keys)} from {[s for s, _ in versions]}")
            docs = sorted({r["primaryDocument"] for _, r in versions})
            if len(docs) > 1:
                st["notes"].append(f"PRIMARY_DOCUMENT_BINDING_CONFLICT {acc}: {docs}; no document is selected")
            if q:
                fdate = min(r["filingDate"] for _, r in q)
                src = sorted(s for s, _ in q)[0]                     # provenance only; never selects a document
                us.append({"acc": acc, "filingDate": fdate, "src": src, "docs": docs,
                           "doc": docs[0] if len(docs) == 1 else None,
                           "refs": [s for s, _ in versions], "conflict": len(keys) > 1})
        st["us"] = sorted(us, key=lambda f: (f["filingDate"], f["acc"]))

    def phase_M3a(self, cid):
        st, fx = self.state[cid], self.state[cid]["fx"]
        if not st["complete"].get("E"):
            for row in ("CAL_NC1", "IS9_N2", "IS11_AWARDS", "IS12C_CLASS", "IS14_SCOPE", "IS13CA_CANDIDATES",
                        "K_C", "US_B"):
                self.record(cid, row, "NOT_ASSESSED_PREREQUISITE", "needs E", "M3a")
            return
        E = st["E"]
        # calendar (independent of SEC; needs E and a candidate priced security)
        if not fx.get("security"):
            self.record(cid, "CAL_NC1", "NOT_ASSESSED_PREREQUISITE", "needs a candidate priced security", "M3a")
        else:
            status, _, stop = self.fetch(cid, "M3a", "CAL", "calendar", f"cal:{fx['exchange']}/{E.year}",
                                         "preregistration")
            if status == "OK":
                st["complete"]["calendar"] = True
                if fx["calendar"]["trading"]:
                    self.record(cid, "CAL_NC1", "CONSISTENT_PENDING_RECORD", "E is a trading day (fixture)", "M3a",
                                ["E", "calendar"])
                else:
                    self.record(cid, "CAL_NC1", "EXCLUSION_PROVISIONAL", "E not a trading day (fixture); mechanical",
                                "M3a", ["E", "calendar"])
            else:
                self.record(cid, "CAL_NC1", "GAP: " + ("BUDGET_EXHAUSTED" if status == "LIMIT"
                                                       else "DOCUMENT_UNAVAILABLE"), "calendar", "M3a")
        # SIC flag: mechanical only; interpretation is review work (R1)
        if st.get("sic") is not None and st["sic"] in fx.get("financial_sic_flags", ()):
            st["flags_extra"] = [{"id": "sic", "row": "IS14_SCOPE", "acc": None}]
        # N2 at E: fixture outcome, evaluated only on complete debt/cash records
        if st["complete"].get("debt_cash_records"):
            cat = "CONSISTENT_PENDING_RECORD" if fx["n2"] == "SOLVED" else "GAP: NET_DEBT_UNRESOLVED"
            self.record(cid, "IS9_N2", cat, f"N2 at E (fixture {fx['n2']})", "M3a", ["E", "debt_cash_records"])
        else:
            self.record(cid, "IS9_N2", "NOT_ASSESSED_PREREQUISITE", "debt/cash records incomplete", "M3a")
        # U_s indexes and instances; the instance name comes from the index, never from the instance itself
        us = st.get("us", [])
        facts = {}
        for f in us:
            acc = f["acc"]
            status, body, _ = self.fetch(cid, "M3a", "SEC", f"index:{acc}", f"sec:archives/{acc}/index.json",
                                         f["src"])
            st["complete"][f"index:{acc}"] = status == "OK"
            if status != "OK":
                f["b"] = status
                continue
            inst = json.loads(body.decode()).get("instance")
            if not inst:
                f["b"] = "INSTANCE_NOT_IDENTIFIABLE"
                continue
            status, _, _ = self.fetch(cid, "M3a", "SEC", f"instance:{acc}", f"sec:archives/{acc}/{inst}",
                                      f"index:{acc}")
            st["complete"][f"instance:{acc}"] = status == "OK"
            if status == "OK":
                facts[acc] = fx["filings"].get(acc, {}).get("facts", {})
            else:
                f["b"] = status
        st["facts"] = facts
        # inventory and flags (mechanical; fixture facts stand in for instance contents)
        flags = list(st.get("flags_extra", []))
        for f in us:
            for fl in fx["filings"].get(f["acc"], {}).get("facts", {}).get("flags", []) if f["acc"] in facts else []:
                flags.append(dict(fl, acc=f["acc"]))
        st["flags"] = sorted(flags, key=lambda x: (us.index(next(u for u in us if u["acc"] == x["acc"]))
                                                   if x["acc"] else -1, x["id"]))
        # R3-2: a disputed primary-document binding on an accession whose instance contents are not declared by the
        # fixture: whether the document is required is unknown, so the binding conflict blocks (never "empty").
        for f in us:
            if f["doc"] is None and f["acc"] in facts and "facts" not in fx["filings"].get(f["acc"], {}):
                f["b"] = "BINDING_CONFLICT"
                st["notes"].append(f"BINDING_REQUIREMENT_UNKNOWN {f['acc']}: instance contents undeclared")
        for row in ("IS11_AWARDS", "IS12C_CLASS", "IS14_SCOPE"):
            if any(fl["row"] == row for fl in st["flags"]):
                self.record(cid, row, "EXCLUSION_PROVISIONAL", "mechanical flag; awaits review", "M3a")
        # flag-source documents (the primary document named by the listing)
        for fl in st["flags"]:
            if fl["acc"] is None:
                st["complete"][f"flagsrc:{fl['id']}"] = st["meta"].get("recent") == "PARSED"
                continue
            f = next(u for u in us if u["acc"] == fl["acc"])
            item = f"doc:{f['acc']}"
            if f["doc"] is None:                                     # R2-C: binding unresolved; nothing fetched
                self.attempted.setdefault(item, "BINDING_CONFLICT")
                f["b"] = "BINDING_CONFLICT"
                st["complete"][item] = False
            elif item not in self.attempted:
                status, _, _ = self.fetch(cid, "M3a", "SEC", item, f"sec:archives/{f['acc']}/{f['doc']}", f["src"])
                st["complete"][item] = status == "OK"
                if status != "OK":
                    f["b"] = status
            st["complete"][f"flagsrc:{fl['id']}"] = st["complete"].get(item, False) and \
                st["complete"].get(f"instance:{fl['acc']}", False)
        # mechanical exclusion at the end of M3a (protocol §4.2 items 1-4, 6-7)
        if self.current(cid, "CAL_NC1") == "EXCLUSION_PROVISIONAL":
            conf = fx["calendar"]
            if conf.get("input_confirmed") and not conf.get("counterevidence"):
                self.record(cid, "CAL_NC1", "EXCLUSION_ESTABLISHED", "NC-1 (VT §3.4); inputs confirmed", "M3a",
                            ["E", "calendar"])
                self.stop_case(cid, "M3a", "CAL_NC1")
            elif conf.get("counterevidence"):
                self.record(cid, "CAL_NC1", "CONFLICT", f"counterevidence {conf['counterevidence']}", "M3a",
                            ["E", "calendar"])

    def review(self, cid, phase, item):
        """Fixture readings stand in for two separately assigned, mutually blinded reviewers (protocol §4.2, §5.2).
        They demonstrate workflow behaviour only and represent no person's judgment."""
        st, fx = self.state[cid], self.state[cid]["fx"]
        spec = fx["reviews"].get(item["id"], {})
        row = item["row"]
        deps = review_dependencies(item)                             # R2-A: from the item, never the caller
        self.review_log.append({"case": cid, "item": item["id"], "row": row, "pos": len(self.ledger), "phase": phase,
                                "n": len(st["rows"].get(row, []))})
        if deps is None:
            return self.record(cid, row, "NOT_ASSESSED_PREREQUISITE",
                               f"review of {item['id']}: no source dependency declared", phase)
        missing = [d for d in deps if self.attempted.get(d) != "OK"]
        if not st["complete"].get("E") or missing:
            return self.record(cid, row, "NOT_ASSESSED_PREREQUISITE",
                               f"review of {item['id']}: inputs incomplete {missing or ['E']}", phase)
        prereq = ["E"]
        readings = {}
        hours = spec.get("hours", {"A": 1.0, "B": 1.0})
        for rv in ("A", "B"):
            if rv not in spec.get("readings", {}):
                continue
            stop = self.res.review(rv, cid, hours[rv])
            if stop:
                st["unfinished"].setdefault(phase, set()).add(stop)
                continue
            readings[rv] = spec["readings"][rv]
        if spec.get("criterion_open"):
            return self.record(cid, row, "CRITERION_OPEN", "depends on an open owner criterion", phase, prereq)
        vals = set(readings.values())
        if len(readings) == 2 and vals == {"EXCLUDE"}:
            known = self.identified_counter(cid, row)                # R3-1: identified now, any checkpoint
            if known:
                return self.record(cid, row, "CONFLICT",
                                   f"readings {readings}; unresolved counterevidence for {row}: {known}",
                                   phase, prereq)
            self.record(cid, row, "EXCLUSION_ESTABLISHED", f"rule {spec['rule']}; readings {readings}", phase,
                        prereq)
            return "STOP"
        if len(vals) == 2:
            return self.record(cid, row, "CONFLICT", f"reviewer disagreement {readings}", phase, prereq)
        if vals == {"EXCLUDE"}:
            return self.record(cid, row, "EXCLUSION_PROVISIONAL", f"one reading only {readings}", phase, prereq)
        if readings and vals == {"NOT_EXCLUDE"}:
            return self.record(cid, row, "CONSISTENT_PENDING_RECORD", f"readings {readings}", phase, prereq)
        return None                                                  # no reading: the earlier record stands

    def identified_counter(self, cid, row):
        """R3-1. Counterevidence for (case, E, row) identified at this moment: from every review item for the row
        (inventoried flags, the SIC flag, and R2 items whatever their scheduled checkpoint) whose own source
        dependencies have all been retrieved. Items whose sources are not yet retrieved contribute nothing."""
        st, fx = self.state[cid], self.state[cid]["fx"]
        items = list(st.get("flags", [])) + [dict(i) for i in fx.get("r2_items", [])]
        out = []
        for it in items:
            if it["row"] != row:
                continue
            deps = review_dependencies(it)
            if deps and all(self.attempted.get(d) == "OK" for d in deps):
                out += [(it["id"], ce) for ce in fx["reviews"].get(it["id"], {}).get("counterevidence", [])]
        return out

    def phase_R1(self, cid):
        st = self.state[cid]
        st["deferred"] = []
        for fl in st.get("flags", []):
            if not st["complete"].get(f"flagsrc:{fl['id']}"):
                st["deferred"].append(fl)
                continue
            st["phases"].add("R1")
            if self.review(cid, "R1", fl) == "STOP":
                self.stop_case(cid, "R1", fl["row"])
                return

    def phase_M3b(self, cid):
        st, fx = self.state[cid], self.state[cid]["fx"]
        if not st["complete"].get("E"):
            self.record(cid, "IS13CD_SCALE", "NOT_ASSESSED_PREREQUISITE", "needs E", "M3b")
            return
        cands = [f for f in st.get("us", []) if st["facts"].get(f["acc"], {}).get("candidates")]
        blocked = []
        for f in cands:
            item = f"doc:{f['acc']}"
            if f["doc"] is None:                                     # R2-C
                self.attempted.setdefault(item, "BINDING_CONFLICT")
            elif item not in self.attempted:
                self.fetch(cid, "M3b", "SEC", item, f"sec:archives/{f['acc']}/{f['doc']}", f["src"])
            st["complete"][item] = self.attempted[item] == "OK"
            if not st["complete"][item]:
                f.setdefault("b", self.attempted[item])
            elif fx["filings"][f["acc"]].get("script"):
                blocked.append(f["acc"])
        if not cands and any(f.get("b") for f in st.get("us", [])):
            self.record(cid, "IS13CD_SCALE", "NOT_ASSESSED_PREREQUISITE", "U_s instances incomplete", "M3b")
        elif not cands:
            self.record(cid, "IS13CD_SCALE", "NOT_ASSESSED_PREREQUISITE", "no candidate found in U_s", "M3b")
        elif any(f.get("b") for f in cands):
            self.record(cid, "IS13CD_SCALE", "NOT_ASSESSED_PREREQUISITE",
                        f"a candidate document is incomplete or unbound: {[(f['acc'], f['b']) for f in cands if f.get('b')]}",
                        "M3b")
        elif blocked:
            self.record(cid, "IS13CD_SCALE", "RULE_BLOCKED", f"strict script boundary: {blocked}", "M3b",
                        [f"doc:{a}" for a in blocked])
        else:
            self.record(cid, "IS13CD_SCALE", "OUT_OF_DIAGNOSTIC_SCOPE", "QD-5 is not implemented here", "M3b",
                        [f"doc:{f['acc']}" for f in cands])

    def phase_M4(self, cid):
        st, fx = self.state[cid], self.state[cid]["fx"]
        price = self.s.get("synthetic_price_source")
        if not price:
            return self.record(cid, "PRICE_NC1", "CAPABILITY_ABSENT", "no approved price source or path", "M4")
        if not (st["complete"].get("E") and fx.get("security")):
            return self.record(cid, "PRICE_NC1", "NOT_ASSESSED_PREREQUISITE", "needs E and a security", "M4")
        status, _, _ = self.fetch(cid, "M4", "PRICE", "price", f"price:{fx['security']}/{st['E']}", "preregistration")
        if status != "OK":
            return self.record(cid, "PRICE_NC1", "GAP: " + ("BUDGET_EXHAUSTED" if status == "LIMIT"
                                                            else "DOCUMENT_UNAVAILABLE"), "price", "M4")
        st["complete"]["price"] = True
        basis = fx.get("price_basis", "UNKNOWN")
        cat = "CONSISTENT_PENDING_RECORD" if basis == "UNADJUSTED_BOUNDED" else "GAP: UNUSABLE_RETRIEVED"
        self.record(cid, "PRICE_NC1", cat, f"synthetic basis {basis}", "M4", ["E", "price"])

    def phase_R2(self, cid):
        st, fx = self.state[cid], self.state[cid]["fx"]
        items = [dict(i, r2=True) for i in fx.get("r2_items", [])]
        for item in items:
            st["phases"].add("R2")
            if self.review(cid, "R2", dict(item, r2=False)) == "STOP":
                return self.stop_case(cid, "R2", item["row"])
        for fl in st.get("deferred", []):
            if st["complete"].get(f"flagsrc:{fl['id']}"):
                st["phases"].add("R2")
                if self.review(cid, "R2", fl) == "STOP":
                    return self.stop_case(cid, "R2", fl["row"])
            else:
                self.record(cid, fl["row"], "EXCLUSION_PROVISIONAL",
                            f"flag {fl['id']} unreviewed: its inputs are incomplete; it cannot stop the case", "R2")

    def finalize(self, cid):
        st = self.state[cid]
        if st["stopped"]:
            assert json.dumps({k: v for k, v in st["rows"].items()}, sort_keys=True, default=str) \
                == st["snapshot_at_stop"], "findings changed after the stop"
            for row in ROWS:
                if row not in st["rows"]:
                    st["rows"][row] = [("stop", "NOT_ASSESSED_STOPPED", f"stopped at {st['stopped'][0]}")]
            return
        meta = st["meta"]
        if "US_B" not in st["rows"]:
            us = st.get("us", [])
            sub = {"LIMIT": "BUDGET_EXHAUSTED", "UNAVAILABLE": "DOCUMENT_UNAVAILABLE",
                   "INSTANCE_NOT_IDENTIFIABLE": "NOT_COLLECTED", "BINDING_CONFLICT": "BINDING_CONFLICT"}
            kinds = sorted({sub[f["b"]] for f in us if f.get("b")} |
                           (set() if st["complete"].get("meta_a") else {"ENUMERATION_INCOMPLETE"}))
            if kinds:
                self.record(cid, "US_B", "GAP: " + "+".join(kinds),
                            f"{[(f['acc'], f['b']) for f in us if f.get('b')]}; notion (a) "
                            f"{'complete' if st['complete'].get('meta_a') else 'incomplete'}", "end")
            else:
                self.record(cid, "US_B", "COMPLETE", f"{len(us)} filings", "end")
        if "K_C" not in st["rows"]:
            self.record(cid, "K_C", "GAP: K_COVERAGE_UNESTABLISHED", "never established by this study", "end")
        if "IS13CA_CANDIDATES" not in st["rows"]:
            found = sorted(a for a, fa in st.get("facts", {}).items() if fa.get("candidates"))
            if found:
                self.record(cid, "IS13CA_CANDIDATES", "CONSISTENT_PENDING_RECORD", f"found in U_s: {found}", "end")
            elif self.current(cid, "US_B") == "COMPLETE":
                self.record(cid, "IS13CA_CANDIDATES", "GAP: NOT_FOUND_IN_SUBSET", "never proof of absence", "end")
            else:
                self.record(cid, "IS13CA_CANDIDATES", self.current(cid, "US_B"), "U_s retrieval incomplete", "end")
        for row in ("IS11_AWARDS", "IS12C_CLASS", "IS14_SCOPE"):
            if row not in st["rows"]:
                ok = self.current(cid, "US_B") == "COMPLETE"
                self.record(cid, row, "GAP: NOT_FOUND" if ok else self.current(cid, "US_B"),
                            "no flag in the retrieved instances; not proof of absence", "end")
        for row in ("C5_CLAIMS", "MAPPING"):
            if row not in st["rows"]:
                self.record(cid, row, "NOT_ASSESSED_PREREQUISITE", "no review item reached", "end")
        assert set(st["rows"]) == set(ROWS), (cid, set(ROWS) - set(st["rows"]))


# ----------------------------------------------------------------------------------------------------------------
def report(run):
    out = []
    s = run.s
    out.append(f"Scenario {s['id']}: {s['title']}")
    for line in s["exercises"]:
        out.append(f"  exercises: {line}")
    out.append("  ledger (seq, t, source, case, item, attempt, outcome, bytes, cost):")
    for e in run.ledger:
        out.append(f"    {e[0]:3d} t={e[1]:6g} {e[2]:5s} {e[3]:4s} {e[4]:28s} #{e[5]} {e[6]:28s} {e[7]} ${e[8]:g}")
    for scope, why in sorted(run.res.stopped.items(), key=str):
        out.append(f"  stop {scope}: {why}")
    for cid, st in run.state.items():
        out.append(f"  case {cid}: phases {[p for p in PHASES if p in st['phases']]}; "
                   f"unfinished {({k: sorted(v) for k, v in sorted(st['unfinished'].items())})}; "
                   f"stopped {st['stopped']}")
        meta = st["meta"]
        if meta.get("Q"):
            out.append(f"      Q(E) {meta['Q']}; pages {dict(sorted(meta['pages'].items()))}")
        for n in st["notes"]:
            out.append(f"      note: {n}")
        if st.get("us") is not None:
            out.append(f"      U_s {[(f['acc'], f['filingDate'], f['refs']) for f in st['us']]}")
        for row in ROWS:
            h = st["rows"][row]
            hist = " -> ".join(f"{c}@{p}" for p, c, _ in h)
            out.append(f"      {row:18s} {hist}  [{h[-1][2]}]")
    return out


def check(run):
    """Fixture expectations plus two structural audits: every request was derived only from items already retrieved
    (asserted in fetch), and every evaluation other than NOT_ASSESSED/GAP had complete inputs."""
    for case, row, phase, inputs, complete, cat in run.evals:
        assert complete or cat.startswith(("NOT_ASSESSED", "GAP")), (case, row)
    for cid, exp in run.s["expect"].items():
        st = run.state[cid]
        for row, cat in exp.get("rows", {}).items():
            assert st["rows"][row][-1][1] == cat, (run.s["id"], cid, row, st["rows"][row], cat)
        for row, hist in exp.get("history", {}).items():
            assert [c for _, c, _ in st["rows"][row]] == hist, (run.s["id"], cid, row, st["rows"][row])
        if "reasons" in exp:
            assert {k: sorted(v) for k, v in st["meta"]["reasons"].items()} == exp["reasons"], \
                (run.s["id"], cid, st["meta"]["reasons"])
        if "Q" in exp:
            assert st["meta"].get("Q") == exp["Q"], (run.s["id"], cid, st["meta"].get("Q"))
        if "items_in_order" in exp:
            got = [e[4] for e in run.ledger if e[3] == cid and e[6] != "LIMIT" and e[5] == 1]
            got = [g for g in got if g in exp["items_in_order"]]
            assert got == exp["items_in_order"], (run.s["id"], cid, got)
        for ph in exp.get("no_phase", ()):
            assert ph not in st["phases"], (run.s["id"], cid, ph, st["phases"])
            assert not any(e[3] == cid and e[4] in exp.get("items_absent", ()) for e in run.ledger), cid
        if "phases" in exp:
            assert [p for p in PHASES if p in st["phases"]] == exp["phases"], (run.s["id"], cid, st["phases"])
        if "unfinished" in exp:
            assert {k: sorted(v) for k, v in st["unfinished"].items()} == exp["unfinished"], \
                (run.s["id"], cid, st["unfinished"])
        if "notes_contain" in exp:
            for n in exp["notes_contain"]:
                assert any(n in x for x in st["notes"]), (run.s["id"], cid, n, st["notes"])
        if "us_refs" in exp:
            assert {f["acc"]: f["refs"] for f in st["us"]} == exp["us_refs"], (run.s["id"], cid, st["us"])
    for cid, exp in run.s["expect"].items():
        if "spent" in exp:
            assert abs(run.res.agg_cost - exp["spent"]) < 1e-9, (run.s["id"], cid, run.res.agg_cost)
        for item in exp.get("items_absent", ()):
            assert not any(e[3] == cid and e[4] == item for e in run.ledger), (run.s["id"], cid, item)
    if "expect_stops" in run.s:
        assert sorted(str(k) for k in run.res.stopped) == run.s["expect_stops"], (run.s["id"], run.res.stopped)
    for item, sources in run.s.get("expect_requested", {}).items():
        assert any(e[4] == item and e[6] == "ok" for e in run.ledger) == sources, (run.s["id"], item)


SUBSTANTIVE = ("EXCLUSION_ESTABLISHED", "EXCLUSION_PROVISIONAL", "CONFLICT", "CONSISTENT_PENDING_RECORD",
               "CRITERION_OPEN")


def _fixture_items(fx):
    """Review-item definitions read directly from the fixture (independent of the engine's own records)."""
    items = {}
    for a, spec in fx["filings"].items():
        for fl in spec.get("facts", {}).get("flags", []):
            items[fl["id"]] = {"kind": "flag", "row": fl["row"], "acc": a}
    for it in fx.get("r2_items", []):
        items[it["id"]] = {"kind": "r2", "row": it["row"], "acc": it.get("source_acc")}
    try:
        sic = json.loads(fx["_bodies"][f"sec:submissions/CIK{fx['cik']}.json"].decode()).get("sic")
    except (KeyError, ValueError, AttributeError):
        sic = None
    if sic is not None and sic in fx.get("financial_sic_flags", ()):
        items["sic"] = {"kind": "sic", "row": "IS14_SCOPE", "acc": None}
    return items


def _independent_deps(defn):
    if defn["kind"] == "sic":
        return ["submissions"]
    return None if not defn["acc"] else [f"instance:{defn['acc']}", f"doc:{defn['acc']}"]


def _ok_before(run, case, item, pos):
    return any(e[3] == case and e[4] == item and e[6] == "ok" and e[0] < pos for e in run.ledger)


def audit_sources(run):
    """R2-A: every substantive review finding had each of its fixture-defined sources retrieved before it.
    For a run without a review log (Revision 1), every substantive R1/R2 finding needs at least one fixture item for
    its condition whose sources were all retrieved."""
    if not hasattr(run, "review_log"):
        for cid, st in run.state.items():
            items = _fixture_items(st["fx"])
            for row, hist in st["rows"].items():
                if not any(p in ("R1", "R2") and c in SUBSTANTIVE for p, c, _ in hist):
                    continue
                ok = [i for i, d in items.items() if d["row"] == row and _independent_deps(d) is not None and
                      all(_ok_before(run, cid, x, 10 ** 9) for x in _independent_deps(d))]
                assert ok, ("finding without a declared source", run.s["id"], cid, row)
        return
    for log in run.review_log:
        st = run.state[log["case"]]
        hist = st["rows"].get(log["row"], [])
        if len(hist) <= log["n"] or hist[log["n"]][1] not in SUBSTANTIVE:
            continue
        defn = _fixture_items(st["fx"])[log["item"]]
        deps = _independent_deps(defn)
        assert deps is not None, ("finding without a declared source", run.s["id"], log)
        for d in deps:
            assert _ok_before(run, log["case"], d, log["pos"]), ("finding before its source", run.s["id"], log, d)


def _identified_at(run, cid, fx, row, pos):
    """Independent restatement of the identification rule (R3-1) over the fixture and the ledger: counterevidence of
    every fixture item for the row whose own sources were all retrieved before ledger position pos."""
    out = []
    for iid, defn in _fixture_items(fx).items():
        deps = _independent_deps(defn)
        if defn["row"] == row and deps and all(_ok_before(run, cid, d, pos) for d in deps):
            out += fx["reviews"].get(iid, {}).get("counterevidence", [])
    return out


def _decisions(run):
    """(case, item, row, pos, category) for every logged review decision."""
    for log in getattr(run, "review_log", []):
        hist = run.state[log["case"]]["rows"].get(log["row"], [])
        if len(hist) > log["n"]:
            yield log["case"], log["item"], log["row"], log["pos"], hist[log["n"]][1]


def audit_counter(run):
    """R2-B/R3-1: no review-established exclusion while counterevidence for its condition was identified at the
    decision; and no look-ahead: a CONFLICT on two EXCLUDE readings needs counterevidence identified at that moment."""
    for cid, iid, row, pos, cat in _decisions(run):
        fx = run.state[cid]["fx"]
        known = _identified_at(run, cid, fx, row, pos)
        if cat == "EXCLUSION_ESTABLISHED":
            assert not known, ("exclusion despite identified counterevidence", run.s["id"], cid, row, known)
        rd = fx["reviews"].get(iid, {}).get("readings", {})
        if cat == "CONFLICT" and set(rd.values()) == {"EXCLUDE"} and len(rd) == 2:
            assert known, ("conflict from counterevidence not yet identified (look-ahead)", run.s["id"], cid, row)


def _fixture_E(fx):
    e = fx.get("e", {})
    return dt.date.fromisoformat(e["E"]) if e.get("outcome") == "SELECTED" else None


def audit_binding(run):
    """R2-C/R3-2: for an accession whose retrieved listings disagree on primaryDocument, decide independently whether
    that document is required by the accepted notion (b): the accession is in U_s (filing date >= E, bound <= T, an
    in-scope form) and its retrieved instance holds a candidate or a flag. Membership is known only when the instance
    was retrieved and the fixture declares its contents; otherwise it is unknown and treated as possibly required.
    Required or unknown: no document fetched, notion (b) not COMPLETE, no substantive finding on it. Not required:
    the conflict stays recorded but does not invalidate completion. No document is ever fetched for a conflict."""
    for cid, st in run.state.items():
        fx = st["fx"]
        bodies = fx["_bodies"]
        listings = {}
        for e in run.ledger:
            if e[3] != cid or e[6] != "ok" or not (e[4] == "submissions" or e[4].startswith("page:")):
                continue
            url = f"sec:submissions/CIK{fx['cik']}.json" if e[4] == "submissions" else f"sec:submissions/{e[4][5:]}"
            try:
                doc = json.loads(bodies[url].decode())
                cols = doc["filings"]["recent"] if e[4] == "submissions" else doc
                for k in range(len(cols["accessionNumber"])):
                    listings.setdefault(cols["accessionNumber"][k], []).append(
                        (cols["filingDate"][k], cols["form"][k], cols["primaryDocument"][k]))
            except (KeyError, ValueError, TypeError, IndexError):
                continue
        E = _fixture_E(fx)
        for a, ls in listings.items():
            if len({x[2] for x in ls}) < 2:
                continue
            assert not any(e[3] == cid and e[4] == f"doc:{a}" for e in run.ledger), ("conflicted doc fetched", cid, a)
            in_us = E is not None and any(f in FORMS and parse_date(d) and dt.date.fromisoformat(d) >= E and visible(d)
                                          for d, f, _ in ls)
            if not in_us:
                continue
            declared = "facts" in fx["filings"].get(a, {})
            known = declared and _ok_before(run, cid, f"instance:{a}", 10 ** 9)
            spec = fx["filings"].get(a, {}).get("facts", {})
            required = (not known) or bool(spec.get("candidates") or spec.get("flags"))
            if not required:
                continue
            if st["rows"].get("US_B"):
                assert st["rows"]["US_B"][-1][1] != "COMPLETE", ("COMPLETE despite a binding conflict", cid, a)
            for c2, iid, row, pos, cat in _decisions(run):
                if c2 == cid and _fixture_items(fx).get(iid, {}).get("acc") == a:
                    assert cat not in SUBSTANTIVE, ("finding on a conflicted binding", cid, iid)


def audit_cost(run):
    """R2-D: recomputed from the ledger: spending never exceeds the authorized amount; no attempt with unknown cost;
    every cost refusal had a known cost above the remainder (or an unknown cost), so free requests are never
    refused for cost."""
    cap = run.s["limits"].get("aggregate_cost") or 0.0
    spent = 0.0
    for e in run.ledger:
        known = run.s["cost"].get(e[2])
        if e[6].startswith("LIMIT:cost"):
            assert known is None or (known > 0 and spent + known > cap + 1e-12), ("free or affordable refused", e)
            continue
        if e[6].startswith("LIMIT"):
            continue
        assert known is not None, ("attempt with unknown cost", e)
        spent += known
        assert spent <= cap + 1e-12, ("spent beyond the authorized amount", e, spent, cap)


AUDITS = (audit_sources, audit_counter, audit_binding, audit_cost)


def negative_controls(scenarios):
    """Each control must fail for its named reason; the valid controls must pass the audits."""
    import copy
    results = []
    by_id = {s["id"]: s for s in scenarios}

    def must_fail(label, fn, marker):
        try:
            fn()
        except (AssertionError, RuntimeError) as e:
            if marker not in repr(e.args):
                raise AssertionError(f"control {label!r} failed for another reason: {e.args!r}")
            results.append(f"  control holds: {label} -> {type(e).__name__} ({marker})")
            return
        raise AssertionError(f"negative control did not fail: {label}")

    def with_patch(obj, name, value, fn):
        old = getattr(obj, name)
        setattr(obj, name, value)
        try:
            fn()
        finally:
            setattr(obj, name, old)

    def audit_all(sid):
        r = Run(copy.deepcopy(by_id[sid])).run()
        for a in AUDITS:
            a(r)

    def flags_only(self, cid, row):                                 # R3-1 reintroduced: R2 items never counted
        st, fx = self.state[cid], self.state[cid]["fx"]
        return [(f["id"], ce) for f in st.get("flags", []) if f["row"] == row
                for ce in fx["reviews"].get(f["id"], {}).get("counterevidence", [])]
    must_fail("R3-1 reintroduced (R2-item counterevidence ignored at R1): audit_counter rejects it",
              lambda: with_patch(Run, "identified_counter", flags_only, lambda: audit_all("R3A")),
              "exclusion despite identified counterevidence")

    def look_ahead(self, cid, row):                                  # pulls forward sources not yet retrieved
        fx = self.state[cid]["fx"]
        items = list(self.state[cid].get("flags", [])) + list(fx.get("r2_items", []))
        return [(i["id"], ce) for i in items if i["row"] == row
                for ce in fx["reviews"].get(i["id"], {}).get("counterevidence", [])]
    must_fail("look-ahead introduced (counterevidence from sources not yet retrieved): audit_counter rejects it",
              lambda: with_patch(Run, "identified_counter", look_ahead, lambda: audit_all("R3B")),
              "look-ahead")

    def first_doc(self, cid, _orig=Run.build_us):
        _orig(self, cid)
        for f in self.state[cid]["us"]:
            f["doc"] = f["docs"][0]
    must_fail("arbitrary binding selection where the document is required: audit_binding rejects it",
              lambda: with_patch(Run, "build_us", first_doc, lambda: audit_all("R3C")), "conflicted doc fetched")

    added = []

    def unknown_as_empty(self, cid, _orig=Run.phase_M3a):          # undeclared contents read as empty
        fx = self.state[cid]["fx"]
        for f in self.state[cid].get("us", []):
            if f["acc"] not in fx["filings"]:
                fx["filings"][f["acc"]] = {"facts": {}}
                added.append((fx, f["acc"]))
        _orig(self, cid)

    def undeclared_scenario():
        s = copy.deepcopy(by_id["R3C"])
        s["cases"] = [c for c in s["cases"] if c["id"] == "C14"]
        r = Run(s).run()
        for fx, a in added:
            fx["filings"].pop(a)                                     # the audit reads the fixture as declared
        for a in AUDITS:
            a(r)
    must_fail("unknown instance membership treated as empty: audit_binding rejects COMPLETE",
              lambda: with_patch(Run, "phase_M3a", unknown_as_empty, undeclared_scenario),
              "COMPLETE despite a binding conflict")

    def r2_binding_audit_rejects_valid():
        import workflow_r2
        r = Run(copy.deepcopy(by_id["R3C"])).run()
        workflow_r2.audit_binding(r)
    must_fail("the Revision 2 binding audit wrongly rejects the valid out-of-requirement controls (R3-2 reproduced)",
              r2_binding_audit_rejects_valid, "COMPLETE despite a binding conflict")
    for sid in ("R3A", "R3B", "R3C"):
        audit_all(sid)
    results.append("  valid controls accepted by every audit: R3A, R3B, R3C")
    must_fail("network access is blocked", lambda: socket.socket(), "network access is blocked")
    return results


def _blocked_network(*a, **k):
    raise RuntimeError("network access is blocked in this offline diagnostic")


def run_all():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import fixtures_r3 as fixtures                                   # noqa: E402
    saved = socket.socket, socket.create_connection
    socket.socket = socket.create_connection = _blocked_network
    try:
        lines = ["Comparison feasibility pilot: offline workflow diagnostic, Revision 3 (synthetic; OFFLINE "
                 "PREPARATION, not execution of phase P or any study phase).",
                 "Simulated limits: request counts and known costs are checked before each request; byte and elapsed "
                 "limits are stop thresholds that an in-flight request may overshoot (a proposal; not approved "
                 "budgets; no spending authorized).", ""]
        for scen in fixtures.SCENARIOS:
            r = Run(scen).run()
            check(r)
            for audit in AUDITS:
                audit(r)
            lines += report(r) + [""]
        lines.append("Independent audits (sources, counterevidence, bindings, cost) hold on every scenario.")
        lines.append("Negative controls (each must fail):")
        lines += negative_controls(fixtures.SCENARIOS)
        lines.append("")
        lines.append(f"{len(fixtures.SCENARIOS)} scenarios; every expectation and audit holds. Synthetic only: no "
                     "collection, no source selected, no issuer adjudicated, no reviewer substituted.")
        return "\n".join(lines) + "\n"
    finally:
        socket.socket, socket.create_connection = saved


if __name__ == "__main__":
    sys.stdout.write(run_all())
