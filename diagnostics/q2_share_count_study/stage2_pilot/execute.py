"""Q2 Stage 2 pilot: invocation harness (owner authorization of 2026-10-23; Revision 2 at e56b067).

    .venv/bin/python diagnostics/q2_share_count_study/stage2_pilot/execute.py freeze <anthropic wheel>
    .venv/bin/python diagnostics/q2_share_count_study/stage2_pilot/execute.py run
    .venv/bin/python diagnostics/q2_share_count_study/stage2_pilot/execute.py analyze

freeze records the authorization inputs (harness, config, rules, packet and request hashes, SDK) before any API
call. run makes at most six token-count and six Messages attempts, sequentially, under execution_config.json:
every attempt is reserved in an append-only, fsynced ledger before dispatch, its raw response bytes are written
before anything parses them, and a reservation without a completion is never repeated. analyze applies the frozen
checks (checks.py) and comparison without repairing any answer. The credential is read only by the SDK.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import sys
import time
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable, Optional

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import budget  # noqa: E402
import checks  # noqa: E402
import packets  # noqa: E402

REPO = packets.REPO
CONFIG_PATH = HERE / "execution_config.json"
EXEC_DIR = HERE / "execution"
REQUEST_DATA_DIR = REPO / "data" / "q2_share_count_study" / "stage2_requests"
HARNESS_FILES = ("execute.py", "checks.py", "packets.py", "budget.py", "execution_config.json", "pilot_rules.json")
COUNT_KEYS = ("model", "system", "messages", "thinking", "output_config")
MESSAGE_KEYS = ("model", "max_tokens", "system", "messages", "thinking", "output_config")


class StopRun(Exception):
    pass


def utc(t: float) -> str:
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).isoformat()


def sha_json(obj: Any) -> str:
    return packets.sha256_bytes(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8"))


def load_config(path: Path = CONFIG_PATH) -> tuple[dict, str]:
    data = path.read_bytes()
    return json.loads(data), packets.sha256_bytes(data)


def build_requests(rules: dict, config: dict, packet_texts: dict[str, str]) -> dict[tuple[str, str], dict]:
    """The frozen request for each (case, role), with the owner-required execution notice prepended."""
    out = {}
    for case, role in config["order"]:
        req = packets.build_request(rules, case, role, packet_texts[case])
        req["messages"][0]["content"] = config["execution_notice"] + "\n\n" + req["messages"][0]["content"]
        out[(case, role)] = req
    return out


def limits_ledger(config: dict) -> budget.Ledger:
    l = config["limits"]
    return budget.Ledger(approved_usd=Decimal(l["stop_threshold_usd"]), max_invocations=l["max_message_attempts"],
                         input_gate_tokens=l["input_gate_tokens"], margin=Decimal(l["estimate_margin"]),
                         allowance_tokens=l["injected_prompt_allowance_tokens"], max_tokens=l["max_tokens"],
                         input_usd_per_mtok=Decimal(l["input_usd_per_mtok"]),
                         output_usd_per_mtok=Decimal(l["output_usd_per_mtok"]), multiplier=Decimal(l["multiplier"]))


# --- durable ledger -------------------------------------------------------------------------------------

class Ledger:
    """Append-only JSON-lines ledger; every line is flushed and fsynced before the next step."""

    def __init__(self, path: Path, config: dict, clock: Callable[[], float]) -> None:
        self.path, self.config, self.clock = path, config, clock
        self.events: list[dict] = [json.loads(l) for l in path.read_text().splitlines()] if path.exists() else []
        self.replay()

    def append(self, event: dict) -> dict:
        event = dict(event, seq=len(self.events) + 1, at=utc(self.clock()))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a") as f:
            f.write(json.dumps(event, sort_keys=True, default=str) + "\n")
            f.flush()
            os.fsync(f.fileno())
        self.events.append(event)
        self.replay()
        return event

    def replay(self) -> None:
        self.money = limits_ledger(self.config)
        self.counts = self.messages = 0
        self.window_start: Optional[float] = None
        self.stopped: Optional[str] = None
        self.pairs: dict[tuple[str, str], dict] = {}
        done = {e["reservation"]: e for e in self.events if e["event"] == "complete"}
        for e in self.events:
            key = (e.get("case"), e.get("role"))
            p = self.pairs.setdefault(key, {}) if e.get("case") else None
            if e["event"] == "reserve" and e["kind"] == "count":
                self.counts += 1
                c = done.get(e["seq"])
                p["count_reserved"] = True
                p["counted_input"] = c.get("input_tokens") if c and c["outcome"] == "OK" else None
            elif e["event"] == "reserve" and e["kind"] == "message":
                self.messages += 1
                if self.window_start is None:
                    self.window_start = e["t"]
                p["message_reserved"] = True
                c = done.get(e["seq"])
                usage = c.get("usage") if c else None
                self.money.record(f"{key[0]}/{key[1]}", e["counted_input"], usage if isinstance(usage, dict) else None)
                if self.money.stopped and not self.stopped:
                    self.stopped = f"ACCOUNTING: {self.money.stopped}"
            elif e["event"] == "not_run":
                p["not_run"] = e["reason"]
            elif e["event"] == "stop" and not self.stopped:
                self.stopped = e["reason"]


# --- transport ------------------------------------------------------------------------------------------

def call(fn: Callable[..., Any], params: dict) -> dict:
    """One attempt through the SDK's raw-response interface. Never retries."""
    import anthropic
    try:
        raw = fn(**params)
        return {"transport": "RETURNED", "status": raw.status_code, "request_id": raw.headers.get("request-id"),
                "body": raw.read()}
    except anthropic.APITimeoutError as e:
        return {"transport": "TIMEOUT", "error": type(e).__name__, "body": None}
    except anthropic.APIConnectionError as e:
        return {"transport": "CONNECTION_ERROR", "error": type(e).__name__, "body": None}
    except anthropic.APIStatusError as e:
        return {"transport": "HTTP_ERROR", "status": e.status_code, "error": type(e).__name__,
                "request_id": e.response.headers.get("request-id"), "body": e.response.content}
    except Exception as e:  # recorded by type only; stops the run
        return {"transport": "CLIENT_EXCEPTION", "error": type(e).__name__, "body": None}


def config_error(res: dict) -> bool:
    if res["transport"] == "CLIENT_EXCEPTION":
        return True
    return res["transport"] == "HTTP_ERROR" and 400 <= res["status"] < 500 and res["status"] != 429


def write_raw(directory: Path, name: str, body: Optional[bytes]) -> Optional[dict]:
    if body is None:
        return None
    directory.mkdir(parents=True, exist_ok=True)
    p = directory / name
    with open(p, "wb") as f:
        f.write(body)
        f.flush()
        os.fsync(f.fileno())
    return {"file": p.name, "sha256": packets.sha256_bytes(body), "bytes": len(body)}


def body_json(body: Optional[bytes]) -> Optional[dict]:
    try:
        v = json.loads(body) if body else None
    except (ValueError, UnicodeDecodeError):
        return None
    return v if isinstance(v, dict) else None


# --- the run ----------------------------------------------------------------------------------------------

def run_pilot(client: Any, config: dict, requests: dict, frozen_request_shas: dict[str, str], exec_dir: Path,
              clock: Callable[[], float] = time.time) -> Ledger:
    led = Ledger(exec_dir / "ledger.jsonl", config, clock)
    resp_dir = exec_dir / "responses"
    lim = config["limits"]

    def stop(reason: str) -> None:
        led.append({"event": "stop", "reason": reason})
        raise StopRun(reason)

    def window_open() -> None:
        if led.window_start is not None and clock() - led.window_start >= lim["start_window_seconds"]:
            stop("START_WINDOW_EXPIRED")

    try:
        if led.stopped:
            raise StopRun(led.stopped)
        for case, role in config["order"]:
            key, label = (case, role), f"{case}_{role}"
            p = led.pairs.get(key, {})
            if p.get("message_reserved") or p.get("not_run"):
                continue
            req = requests[key]
            if sha_json(req) != frozen_request_shas[label]:
                stop(f"REQUEST_DIFFERS_FROM_FREEZE {label}")
            counted = p.get("counted_input")
            if counted is None:
                if p.get("count_reserved"):
                    led.append({"event": "not_run", "case": case, "role": role,
                                "reason": "COUNT_ATTEMPT_FAILED_OR_UNCERTAIN"})
                    continue
                if led.counts >= lim["max_count_attempts"]:
                    stop("COUNT_ATTEMPT_LIMIT")
                window_open()
                r = led.append({"event": "reserve", "kind": "count", "case": case, "role": role,
                                "request_sha256": frozen_request_shas[label], "t": clock()})
                res = call(client.messages.with_raw_response.count_tokens, {k: req[k] for k in COUNT_KEYS})
                raw = write_raw(resp_dir, f"{r['seq']:02d}_{label}_count.json", res.get("body"))
                body = body_json(res.get("body"))
                tokens = body.get("input_tokens") if body and res["transport"] == "RETURNED" else None
                ok = res["transport"] == "RETURNED" and res["status"] == 200 and isinstance(tokens, int)
                led.append({"event": "complete", "reservation": r["seq"], "kind": "count", "case": case, "role": role,
                            "outcome": "OK" if ok else "FAILED", "input_tokens": tokens if ok else None,
                            "transport": res["transport"], "status": res.get("status"),
                            "request_id": res.get("request_id"), "error": res.get("error"), "raw": raw})
                if config_error(res):
                    stop(f"{res['transport']}_{res.get('status')}_ON_COUNT {label}")
                if not ok:
                    led.append({"event": "not_run", "case": case, "role": role, "reason": "COUNT_FAILED"})
                    continue
                counted = tokens
            allowed, why = led.money.preflight(counted)
            if not allowed:
                if why == "INPUT_GATE_EXCEEDED":
                    led.append({"event": "not_run", "case": case, "role": role, "reason": why,
                                "counted_input": counted})
                    continue
                stop(why)
            if led.messages >= lim["max_message_attempts"]:
                stop("MESSAGE_ATTEMPT_LIMIT")
            window_open()
            upper = led.money.upper_estimate(counted)
            r = led.append({"event": "reserve", "kind": "message", "case": case, "role": role,
                            "request_sha256": frozen_request_shas[label], "counted_input": counted,
                            "upper_estimate_usd": str(upper), "t": clock()})
            res = call(client.messages.with_raw_response.create, {k: req[k] for k in MESSAGE_KEYS})
            raw = write_raw(resp_dir, f"{r['seq']:02d}_{label}_message.json", res.get("body"))
            body = body_json(res.get("body")) if res["transport"] == "RETURNED" else None
            usage = body.get("usage") if body else None
            led.append({"event": "complete", "reservation": r["seq"], "kind": "message", "case": case, "role": role,
                        "transport": res["transport"], "status": res.get("status"),
                        "request_id": res.get("request_id"), "error": res.get("error"), "raw": raw,
                        "stop_reason": body.get("stop_reason") if body else None,
                        "model": body.get("model") if body else None,
                        "usage": usage if isinstance(usage, dict) else None})
            if config_error(res):
                stop(f"{res['transport']}_{res.get('status')}_ON_MESSAGE {label}")
            if led.stopped:
                stop(led.stopped)
    except StopRun:
        pass
    return led


# --- analysis ---------------------------------------------------------------------------------------------

def response_record(case: str, role: str, complete: Optional[dict], exec_dir: Path) -> dict:
    rec = {"case_id": case, "role": role, "transport": "NOT_SENT", "stop_reason": None, "text": None, "usage": None}
    if complete is None:
        return dict(rec, transport="NO_RESPONSE_RECORDED")
    if complete["transport"] != "RETURNED" or complete.get("status") != 200:
        return dict(rec, transport=complete["transport"])
    body = body_json((exec_dir / "responses" / complete["raw"]["file"]).read_bytes()) if complete.get("raw") else None
    if body is None:
        return dict(rec, transport="RETURNED")
    text = "".join(b.get("text", "") for b in body.get("content") or [] if b.get("type") == "text")
    return dict(rec, transport="RETURNED", stop_reason=body.get("stop_reason"), text=text, usage=body.get("usage"))


def not_run_result(case: str, role: str, rules: dict, reason: str) -> dict:
    return {"case_id": case, "role": role, "response_state": "NOT_RUN", "state_detail": reason, "usage": None,
            "statements": {}, "unresolved_questions": [],
            "answers": {s["id"]: {"checked_kind": "NO_CHECKED_ANSWER", "checked_value": None,
                                  "reasons": [f"NOT_RUN_{reason}"]} for s in rules["cases"][case]["sub_questions"]}}


def annotate(chk: dict, packet: dict) -> dict:
    """Owner-required qualifications (execution_config.json -> post_check_annotations). Checked values unchanged."""
    by_id = {x["id"]: x for x in packet["excerpts"]}
    out = {}
    for qid, a in chk["answers"].items():
        if a.get("checked_kind") != "SUBSTANTIVE":
            continue
        ex = [by_id[chk["statements"][i]["excerpt_id"]] for i in a["surviving_support"]]
        mapping = sorted({x["id"] for x in ex if x["part"] in ("CL", "CP")})
        other = sorted({x["id"] for x in ex if x["part"] not in ("CL", "CP")})
        sources = {x.get("origin_key") or x["family"] for x in ex}
        notes = (["QUALIFIED_UNVERIFIED_MAPPING"] if mapping else []) + (["SINGLE_SOURCE_SUPPORT"] if len(sources) == 1 else [])
        out[qid] = {"annotations": notes, "mapping_support": mapping, "non_mapping_support": other,
                    "distinct_sources": len(sources)}
    return out


def reading_class(a: dict, ann: Optional[dict]) -> str:
    kind = a.get("checked_kind")
    if kind == "SUBSTANTIVE":
        return "QUALIFIED" if ann and "QUALIFIED_UNVERIFIED_MAPPING" in ann["annotations"] else "SUPPORTED_BY_CHECKS"
    return kind


def analyze(rules: dict, config: dict, exec_dir: Path, packet_dir: Path, files_for: Callable[[dict], dict]) -> dict:
    led = Ledger(exec_dir / "ledger.jsonl", config, time.time)
    completes = {}
    for e in led.events:
        if e["event"] == "complete" and e["kind"] == "message":
            completes[(e["case"], e["role"])] = e
    results: dict = {}
    for case, role in config["order"]:
        packet = json.loads((packet_dir / f"{case}_packet.json").read_text())
        p = led.pairs.get((case, role), {})
        if not p.get("message_reserved"):
            chk = not_run_result(case, role, rules, p.get("not_run") or led.stopped or "NOT_REACHED")
        else:
            rec = response_record(case, role, completes.get((case, role)), exec_dir)
            chk = checks.check_response(rec, rules, packet, files_for(packet))
        chk["annotations"] = annotate(chk, packet) if chk["response_state"] == "COMPLETE" else {}
        results.setdefault(case, {"packet": packet})[role] = chk
    out_dir = exec_dir / "checks"
    out_dir.mkdir(parents=True, exist_ok=True)
    summary: dict[str, Any] = {"cases": {}}
    for case, r in results.items():
        for role in ("INITIAL_READER", "BLINDED_VERIFIER"):
            (out_dir / f"{case}_{role}.json").write_text(json.dumps(r[role], indent=2, sort_keys=True, default=str) + "\n")
        cmp = checks.compare(r["INITIAL_READER"], r["BLINDED_VERIFIER"], rules, r["packet"])
        for qid, row in cmp["sub_questions"].items():
            for role, side in (("INITIAL_READER", "reader"), ("BLINDED_VERIFIER", "verifier")):
                ann = r[role]["annotations"].get(qid)
                row[side]["annotations"] = ann
                row[side]["reading_class"] = reading_class(r[role]["answers"][qid], ann)
        (out_dir / f"{case}_comparison.json").write_text(json.dumps(cmp, indent=2, sort_keys=True, default=str) + "\n")
        summary["cases"][case] = cmp
    m = led.money
    summary["usage"] = {
        "count_attempts": led.counts, "message_attempts": led.messages, "stopped": led.stopped,
        "ledger_charged_usd": str(m.charged()), "stop_threshold_usd": config["limits"]["stop_threshold_usd"],
        "entries": [{k: str(v) if isinstance(v, Decimal) else v for k, v in e.items()} for e in m.entries],
        "reported_tokens": {k: sum((e.get("usage") or {}).get(k) or 0 for e in completes.values())
                            for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens",
                                      "cache_read_input_tokens")},
        "counted_input": {f"{c}_{r}": p.get("counted_input") for (c, r), p in led.pairs.items()},
        "not_run": {f"{c}_{r}": p["not_run"] for (c, r), p in led.pairs.items() if p.get("not_run")}}
    (exec_dir / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True, default=str) + "\n")
    return summary


# --- command line -----------------------------------------------------------------------------------------

def frozen_inputs() -> tuple[dict, str, dict, str, dict]:
    rules, rules_sha = packets.load_rules()
    config, config_sha = load_config()
    manifest = json.loads(packets.MANIFEST_PATH.read_text())
    texts = {}
    for case in rules["cases"]:
        data = (packets.PACKET_DIR / f"{case}_packet.txt").read_bytes()
        if packets.sha256_bytes(data) != manifest["cases"][case]["packet_sha256"]:
            raise SystemExit(f"packet hash differs from the manifest: {case}")
        texts[case] = data.decode("utf-8")
    return rules, rules_sha, config, config_sha, {"texts": texts, "manifest": manifest}


def harness_hashes() -> dict[str, str]:
    return {n: packets.sha256_bytes((HERE / n).read_bytes()) for n in HARNESS_FILES}


def freeze(wheel: Path) -> None:
    import anthropic
    import base64
    import csv
    import io
    import zipfile
    path = EXEC_DIR / "freeze.json"
    if path.exists():
        raise SystemExit("freeze.json already exists; it is never rewritten")
    if not (EXEC_DIR / "AUTHORIZATION.md").exists():
        raise SystemExit("execution/AUTHORIZATION.md must be written first")
    rules, rules_sha, config, config_sha, pk = frozen_inputs()
    requests = build_requests(rules, config, pk["texts"])
    REQUEST_DATA_DIR.mkdir(parents=True, exist_ok=True)
    reqs = {}
    for (case, role), req in requests.items():
        label = f"{case}_{role}"
        plain = packets.build_request(rules, case, role, pk["texts"][case])
        plain_sha = sha_json(plain)
        if plain_sha != pk["manifest"]["cases"][case]["requests"][role]["request_json_sha256"]:
            raise SystemExit(f"request without notice differs from the packet manifest: {label}")
        blob = json.dumps(req, sort_keys=True, ensure_ascii=False).encode("utf-8")
        (REQUEST_DATA_DIR / f"{label}.json").write_bytes(blob)
        reqs[label] = {"request_sha256": packets.sha256_bytes(blob), "request_bytes": len(blob),
                       "request_without_notice_sha256": plain_sha,
                       "system_sha256": packets.sha256_bytes(req["system"].encode("utf-8")),
                       "schema_sha256": sha_json(req["output_config"]["format"]["schema"]),
                       "user_message_sha256": packets.sha256_bytes(req["messages"][0]["content"].encode("utf-8")),
                       "packet_sha256": pk["manifest"]["cases"][case]["packet_sha256"]}
    site = Path(anthropic.__file__).resolve().parent.parent
    z = zipfile.ZipFile(wheel)
    record = z.read(next(n for n in z.namelist() if n.endswith(".dist-info/RECORD"))).decode()
    checked = mismatched = 0
    for name, h, _ in csv.reader(io.StringIO(record)):
        if not h:
            continue
        algo, digest = h.split("=", 1)
        got = base64.urlsafe_b64encode(hashlib.new(algo, (site / name).read_bytes()).digest()).rstrip(b"=").decode()
        checked += 1
        mismatched += got != digest
    record = {
        "harness_version": config["harness_version"], "frozen_at": utc(time.time()),
        "harness_files_sha256": harness_hashes(), "execution_config_sha256": config_sha, "rules_sha256": rules_sha,
        "authorization_sha256": packets.sha256_bytes((EXEC_DIR / "AUTHORIZATION.md").read_bytes()),
        "execution_notice_sha256": packets.sha256_bytes(config["execution_notice"].encode("utf-8")),
        "requests": reqs,
        "sdk": {"package": "anthropic", "version": anthropic.__version__,
                "wheel": wheel.name, "wheel_sha256": packets.sha256_bytes(wheel.read_bytes()),
                "installed_files_checked_against_wheel_record": checked, "mismatched": mismatched,
                "installed_by_this_run": False},
        "python": sys.version.split()[0],
    }
    if mismatched:
        raise SystemExit("installed SDK differs from the wheel")
    EXEC_DIR.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    print(json.dumps({k: record[k] for k in ("harness_version", "rules_sha256", "execution_config_sha256")} |
                     {"requests": {k: v["request_sha256"] for k, v in reqs.items()}}, indent=2))


def run_cli() -> None:
    import anthropic
    freeze_rec = json.loads((EXEC_DIR / "freeze.json").read_text())
    if harness_hashes() != freeze_rec["harness_files_sha256"]:
        raise SystemExit("harness files differ from the freeze record")
    if anthropic.__version__ != freeze_rec["sdk"]["version"]:
        raise SystemExit("SDK version differs from the freeze record")
    if "ANTHROPIC_API_KEY" not in os.environ:
        raise SystemExit("NO_CREDENTIAL: ANTHROPIC_API_KEY is not configured; stopping")
    rules, _, config, _, pk = frozen_inputs()
    requests = build_requests(rules, config, pk["texts"])
    client = anthropic.Anthropic(max_retries=config["limits"]["client_max_retries"],
                                 timeout=config["limits"]["client_timeout_seconds"])
    if str(client.base_url).rstrip("/") != config["endpoint"]:
        raise SystemExit("unexpected API endpoint configured; stopping")
    led = run_pilot(client, config, requests, {k: v["request_sha256"] for k, v in freeze_rec["requests"].items()},
                    EXEC_DIR)
    print(json.dumps({"count_attempts": led.counts, "message_attempts": led.messages, "stopped": led.stopped,
                      "charged_usd": str(led.money.charged())}, indent=2))


def analyze_cli() -> None:
    rules, _, config, _, _ = frozen_inputs()

    def files_for(packet: dict) -> dict:
        return {n: REPO / p for n, p in packet["source_files"].items()}
    s = analyze(rules, config, EXEC_DIR, packets.PACKET_DIR, files_for)
    print(json.dumps(s["usage"], indent=2, default=str))


if __name__ == "__main__":
    cmd = sys.argv[1:2]
    if cmd == ["freeze"] and len(sys.argv) == 3:
        freeze(Path(sys.argv[2]))
    elif cmd == ["run"]:
        run_cli()
    elif cmd == ["analyze"]:
        analyze_cli()
    else:
        raise SystemExit("usage: execute.py freeze <wheel> | run | analyze")
