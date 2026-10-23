"""Q2 Stage 2 pilot: collection of the nine listed SEC documents (standard library only).

    python3 diagnostics/q2_share_count_study/stage2_pilot/collect.py

Fetches exactly the documents in pilot_rules.json, in order, under its limits (12 HTTP requests including
retries, 20,000,000 downloaded bytes, 15 minutes). Stops on HTTP 403 or an exhausted limit. A missing document is
recorded as missing and never substituted. Files go to the git-ignored data/q2_share_count_study/stage2_raw/;
the manifest (URLs, statuses, bytes, sha256) is written next to this script.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from packets import STAGE2_RAW, load_rules  # noqa: E402
from study import Budget, StopCollection, read_streaming  # noqa: E402  (Stage 1 accounting, read-only)

MANIFEST_PATH = HERE / "collection_manifest.json"


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def planned(rules: dict) -> list[dict]:
    c = rules["collection"]
    out = []
    for case, kind in c["documents_in_order"]:
        cfg = rules["cases"][case]
        name, size = cfg["documents"][kind]
        out.append({"case": case, "kind": kind, "file": name, "index_bytes": size,
                    "url": c["url_template"].format(cik=cfg["cik"], accession_nodash=cfg["accession"].replace("-", ""),
                                                    file=name)})
    return out


def collect(rules: dict, raw_dir: Path = STAGE2_RAW, opener: Callable[..., Any] = urllib.request.urlopen,
            sleep: Callable[[float], None] = time.sleep, clock: Callable[[], float] = time.monotonic) -> dict:
    c = rules["collection"]
    docs = planned(rules)
    existing = [d["file"] for d in docs if (raw_dir / d["file"]).exists()]
    if existing:
        raise SystemExit(f"refusing to collect: targets already exist: {existing}")
    budget = Budget(c["max_requests"], c["max_bytes"], c["max_elapsed_seconds"], clock)
    manifest = {"started_at": now(), "documents": [], "stop": None}
    last = [None]

    def pace() -> None:
        if last[0] is not None:
            wait = c["min_request_interval_seconds"] - (clock() - last[0])
            if wait > 0:
                sleep(wait)
        last[0] = clock()

    for d in docs:
        entry = dict(d, attempts=[], status="NOT_ATTEMPTED", bytes=0, sha256=None)
        manifest["documents"].append(entry)
        if manifest["stop"]:
            continue
        try:
            for attempt in range(c["max_attempts"]):
                budget.before_request()
                pace()
                att = {"started_at": now()}
                entry["attempts"].append(att)
                req = urllib.request.Request(d["url"], headers={"User-Agent": c["user_agent"],
                                                                 "Accept-Encoding": "identity"})
                try:
                    with opener(req, timeout=c["timeout_seconds"]) as resp:
                        body = read_streaming(resp, budget)
                        att["status"] = getattr(resp, "status", 200)
                except urllib.error.HTTPError as e:
                    att["status"] = e.code
                    e.close()
                    if e.code == 403:
                        raise StopCollection("ACCESS_DENIED", d["url"])
                    if e.code in c["retry_statuses"] and attempt + 1 < c["max_attempts"]:
                        sleep(c["backoff_seconds"][attempt])
                        continue
                    entry["status"] = "DOCUMENT_MISSING"
                    break
                except StopCollection:
                    att["status"] = "STOPPED_DURING_DOWNLOAD"
                    raise
                except (urllib.error.URLError, TimeoutError, OSError) as e:
                    att["status"] = f"NETWORK_ERROR:{type(e).__name__}"
                    if attempt + 1 < c["max_attempts"]:
                        sleep(c["backoff_seconds"][attempt])
                        continue
                    entry["status"] = "DOCUMENT_MISSING"
                    break
                raw_dir.mkdir(parents=True, exist_ok=True)
                (raw_dir / d["file"]).write_bytes(body)
                entry.update({"status": "COLLECTED", "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(),
                              "matches_index_size": len(body) == d["index_bytes"]})
                break
        except StopCollection as s:
            entry["status"] = "STOPPED"
            manifest["stop"] = {"reason": s.reason, "detail": s.detail}
    manifest.update({"finished_at": now(), "usage": {"requests": budget.requests, "bytes": budget.bytes,
                                                      "elapsed_seconds": round(clock() - budget.start, 3)},
                     "limits": {k: c[k] for k in ("max_requests", "max_bytes", "max_elapsed_seconds")}})
    return manifest


def main() -> None:
    rules, rules_sha = load_rules()
    manifest = collect(rules)
    manifest["rules_sha256"] = rules_sha
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"usage": manifest["usage"], "stop": manifest["stop"],
                      "documents": [(d["file"], d["status"], d["bytes"]) for d in manifest["documents"]]}, indent=2))


if __name__ == "__main__":
    main()
