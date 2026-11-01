"""Durable research storage for the metadata/snapshot slice harness (synthetic preparation only).

Standard-library adapters for the append-only ledger and the immutable raw store of proposal §4 and §5.5, as stated
in STORAGE_PREPARATION_NOTE.md. They plug into harness_r3.Run through its existing interfaces: the ledger is a list
whose `append` writes durably first, and the store offers `put(url, body)` and a `files` mapping. No harness rule
changes. Research only: no production schema or canonical record. Used only with temporary test roots.
"""
import hashlib
import json
import os

GENESIS = "0" * 64
FAULT = None            # e.g. "ledger:before:attempt_start:3", "store:partial:3"; set only by the test driver
_FAULT_COUNTS = {}


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def crash_point(name):
    """Kills the process abruptly (no cleanup, no flush) at the n-th arrival at `name` when FAULT selects it."""
    if FAULT is None:
        return
    _FAULT_COUNTS[name] = _FAULT_COUNTS.get(name, 0) + 1
    point, _, n = FAULT.rpartition(":")
    if point == name and _FAULT_COUNTS[name] == int(n):
        os._exit(77)


def layout(root, run_id):
    raw = os.path.join(root, "data", "comparison_metadata_snapshot", "raw", run_id)
    return {"ledger": os.path.join(root, "diagnostics", "comparison_metadata_snapshot", "ledger.jsonl"),
            "raw": raw, "partial": os.path.join(raw, "partial")}


def _fsync_dir(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _write_all(fd, data):
    view = memoryview(data)
    while view:
        n = os.write(fd, view)
        view = view[n:]


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def encode_line(rec, seq, prev):
    body = dict(rec, _seq=seq, _prev=prev)
    return (canonical(dict(body, _h=sha256_bytes(canonical(body).encode()))) + "\n").encode()


def read_ledger(path):
    """Reads the ledger bytes without modifying them. -> (records, defects, last line hash)."""
    with open(path, "rb") as f:
        data = f.read()
    parts = data.split(b"\n")
    tail = parts.pop()
    records, defects, prev = [], [], GENESIS
    for i, line in enumerate(parts):
        try:
            obj = json.loads(line.decode("utf-8"))
            if not isinstance(obj, dict):
                raise ValueError("not an object")
        except (ValueError, UnicodeDecodeError):
            defects.append(f"MALFORMED_RECORD line {i}")
            prev = sha256_bytes(line + b"\n")
            continue
        h = obj.pop("_h", None)
        if h != sha256_bytes(canonical(obj).encode()):
            defects.append(f"ALTERED_RECORD line {i}")
        if obj.get("_seq") != i or obj.get("_prev") != prev:
            defects.append(f"CHAIN_BROKEN line {i}")
        prev = sha256_bytes(line + b"\n")
        records.append({k: v for k, v in obj.items() if k not in ("_seq", "_prev")})
    if tail:
        defects.append(f"TRUNCATED_TAIL {len(tail)} bytes after line {len(parts) - 1}")
    return records, defects, prev


class DurableLedger(list):
    """Append-only: each record is written and fsynced before it joins the in-memory view."""

    def __init__(self, path, records, last_hash):
        super().__init__(records)
        self.path, self.prev = path, last_hash

    def append(self, rec):
        crash_point(f"ledger:before:{rec['type']}")
        line = encode_line(rec, len(self), self.prev)
        new = not os.path.exists(self.path)
        fd = os.open(self.path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
        try:
            _write_all(fd, line)
            os.fsync(fd)
        finally:
            os.close(fd)
        if new:
            _fsync_dir(os.path.dirname(self.path))
        self.prev = sha256_bytes(line)
        super().append(rec)
        crash_point(f"ledger:after:{rec['type']}")


def promote(part, final):
    """Hard link: never replaces an existing name. Returns False when the final name already exists."""
    try:
        os.link(part, final)
        return True
    except FileExistsError:
        return False


class DurableRawStore:
    """Create-only, content-addressed raw files. A body is written under partial/, fsynced, then linked to its final
    name; an existing name is never replaced."""

    def __init__(self, raw_dir, ledger, files):
        self.dir, self.partial, self.ledger, self.files = raw_dir, os.path.join(raw_dir, "partial"), ledger, files

    def put(self, url, body):
        base = url.rsplit("/", 1)[-1]
        name = f"{sha256_bytes(body)[:16]}_{base}"
        final = os.path.join(self.dir, name)
        os.makedirs(self.partial, exist_ok=True)
        part = os.path.join(self.partial, f"L{len(self.ledger):06d}_{base}.part")
        fd = os.open(part, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
        try:
            half = len(body) // 2
            _write_all(fd, body[:half])
            os.fsync(fd)
            crash_point("store:partial")
            _write_all(fd, body[half:])
            os.fsync(fd)
        finally:
            os.close(fd)
        _fsync_dir(self.partial)
        if not promote(part, final):
            with open(final, "rb") as f:
                if f.read() != body:
                    raise RuntimeError(f"refusing to overwrite raw file {name}")
        _fsync_dir(self.dir)
        os.unlink(part)
        _fsync_dir(self.partial)
        crash_point("store:after_promote")
        self.files[name] = body
        return name


# ------------------------------------------------------------------------------------------------------------
BINDING_FIELDS = ("run_id", "authorization", "config", "T", "cases", "code_pins", "input_pins")


def check_binding(first, binding):
    if not first or first.get("type") != "run_binding":
        return ["MISSING_BINDING"]
    return [f"INCOMPATIBLE_RUN: {k}" for k in BINDING_FIELDS if canonical(first.get(k)) != canonical(binding[k])]


def verify_bodies(records, raw_dir):
    """Every body an attempt_end references must exist and match its recorded sha256."""
    defects, files = [], {}
    for e in records:
        if e.get("type") == "attempt_end" and e.get("raw"):
            path = os.path.join(raw_dir, e["raw"])
            if not os.path.isfile(path):
                defects.append(f"MISSING_BODY {e['raw']}")
                continue
            with open(path, "rb") as f:
                body = f.read()
            if sha256_bytes(body) != e["sha256"]:
                defects.append(f"ALTERED_BODY {e['raw']}")
                continue
            files[e["raw"]] = body
    return defects, files


def find_orphans(raw_dir, referenced):
    out = []
    if not os.path.isdir(raw_dir):
        return out
    for name in sorted(os.listdir(raw_dir)):
        path = os.path.join(raw_dir, name)
        if os.path.isfile(path) and name not in referenced:
            with open(path, "rb") as f:
                b = f.read()
            out.append({"kind": "UNREFERENCED_RAW", "name": name, "sha256": sha256_bytes(b), "bytes": len(b)})
    pdir = os.path.join(raw_dir, "partial")
    if os.path.isdir(pdir):
        for name in sorted(os.listdir(pdir)):
            with open(os.path.join(pdir, name), "rb") as f:
                b = f.read()
            out.append({"kind": "PARTIAL_BODY", "name": name, "sha256": sha256_bytes(b), "bytes": len(b)})
    return out


def recovery_hook(ledger, store, report):
    """Safe recovery does nothing here: unknowns stay unknown. Negative controls replace this hook."""
    return None


def open_run(root, binding, accounting):
    """-> {"ok": bool, "refused": [...], "ledger", "store", "report"}. A refusal writes nothing."""
    lay = layout(root, binding["run_id"])
    report = {"defects": [], "orphans": [], "unknown_bytes": [], "unknown_elapsed": [], "permits_requests": None}
    if not os.path.exists(lay["ledger"]):
        if os.path.isdir(lay["raw"]) and os.listdir(lay["raw"]):
            return {"ok": False, "refused": ["ORPHAN_STORE"], "report": report}
        os.makedirs(os.path.dirname(lay["ledger"]), exist_ok=True)
        os.makedirs(lay["raw"], exist_ok=True)
        ledger = DurableLedger(lay["ledger"], [], GENESIS)
        ledger.append(dict(type="run_binding", **binding))
        report["permits_requests"] = True
        return {"ok": True, "refused": [], "ledger": ledger, "store": DurableRawStore(lay["raw"], ledger, {}),
                "report": report}
    records, defects, last = read_ledger(lay["ledger"])
    if defects:
        report["defects"] = defects
        return {"ok": False, "refused": ["LEDGER_DEFECT"], "report": report}
    refused = check_binding(records[0] if records else None, binding)
    if refused:
        return {"ok": False, "refused": refused, "report": report}
    body_defects, files = verify_bodies(records, lay["raw"])
    report["orphans"] = find_orphans(lay["raw"], set(files) | {d.split(" ", 1)[1] for d in body_defects})
    if body_defects:
        report["defects"] = body_defects
        return {"ok": False, "refused": ["STORE_DEFECT"], "report": report}
    ledger = DurableLedger(lay["ledger"], records, last)
    store = DurableRawStore(lay["raw"], ledger, files)
    recovery_hook(ledger, store, report)
    acct = accounting(list(ledger), "__REOPEN__")
    report["unknown_bytes"], report["unknown_elapsed"] = acct["unknown_bytes"], acct["unknown_elapsed"]
    report["permits_requests"] = not acct["unknown_bytes"] and not acct["unknown_elapsed"]
    report["known"] = {"aggregate_requests": acct["aggregate_requests"], "aggregate_bytes": acct["aggregate_bytes"],
                       "closed_elapsed": round(acct["closed_elapsed"], 6)}
    return {"ok": True, "refused": [], "ledger": ledger, "store": store, "report": report}
