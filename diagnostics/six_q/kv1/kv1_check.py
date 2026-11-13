"""KV-1: verify every quote in kv1_metrics.json verbatim against the rendered release. Exit 1 on any miss."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kv1  # noqa: E402

tx = kv1.text("sec/filings/kv1/KVYO_ex991.htm")
M = json.loads((HERE / "kv1_metrics.json").read_text())
bad = [q["key"] for q in M["quotes"] if q["text"] not in tx]
print(f"{len(M['quotes'])} quotes checked, {len(bad)} not found", bad)
sys.exit(1 if bad else 0)
