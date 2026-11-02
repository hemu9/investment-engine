"""Local demo frontend for the metadata/snapshot slice (SYNTHETIC ONLY; authorizes nothing).

  python3 -I diagnostics/comparison_metadata_snapshot/demo/server.py              # serve at http://127.0.0.1:8765
  python3 -I diagnostics/comparison_metadata_snapshot/demo/server.py --port 9000
  python3 -I diagnostics/comparison_metadata_snapshot/demo/server.py --export /path/to/demo.html
        # precompute every scenario into one self-contained HTML file (create-only; refuses an existing path)

Binds to 127.0.0.1 only. This process imports `netblock`, so it can make no outbound connection; each scenario's
pipeline processes import it too. The page loads nothing from the internet.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import netblock  # noqa: E402,F401

import argparse  # noqa: E402
import http.server  # noqa: E402
import json  # noqa: E402
import threading  # noqa: E402

sys.path.insert(0, HERE)
import scenarios as SC  # noqa: E402

LOCK = threading.Lock()                       # one scenario at a time; each uses its own temporary root anyway


def page(embedded=None):
    with open(os.path.join(HERE, "index.html"), encoding="utf-8") as f:
        html = f.read()
    data = "null" if embedded is None else json.dumps(embedded).replace("</", "<\\/")
    return html.replace("/*__EMBEDDED_DATA__*/null", data)


class Handler(http.server.BaseHTTPRequestHandler):
    server_version = "slice-demo"

    def send(self, code, body, ctype):
        b = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'unsafe-inline'; "
                                                   "script-src 'unsafe-inline'; connect-src 'self'")
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            return self.send(200, page(), "text/html; charset=utf-8")
        if self.path == "/api/candidate":
            return self.send(200, json.dumps(SC.candidate()), "application/json")
        if self.path == "/api/scenarios":
            return self.send(200, json.dumps([{"name": k, "title": t, "about": a} for k, (t, _, a) in SC.SCENARIOS.items()]),
                             "application/json")
        return self.send(404, json.dumps({"error": "not found"}), "application/json")

    def do_POST(self):
        name = self.path.rsplit("/", 1)[-1]
        if not self.path.startswith("/api/scenario/") or name not in SC.SCENARIOS:
            return self.send(404, json.dumps({"error": "unknown scenario"}), "application/json")
        with LOCK:
            try:
                res = SC.run_scenario(name)
            except Exception as e:                      # shown to the presenter; nothing is retried or hidden
                return self.send(500, json.dumps({"error": f"{type(e).__name__}: {e}"}), "application/json")
        return self.send(200, json.dumps(res), "application/json")

    def log_message(self, fmt, *args):
        sys.stderr.write("demo: " + (fmt % args) + "\n")


def export(path):
    if os.path.exists(path):
        sys.stderr.write(f"refused: {path} exists (create-only)\n")
        return 3
    data = {"candidate": SC.candidate(),
            "scenarios": [{"name": k, "title": t, "about": a} for k, (t, _, a) in SC.SCENARIOS.items()],
            "results": {k: SC.run_scenario(k) for k in SC.SCENARIOS}}
    with open(path, "x", encoding="utf-8") as f:
        f.write(page(data))
    print(json.dumps({"status": "WRITTEN", "path": path, "scenarios": sorted(data["results"])}))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Local synthetic demo of the metadata/snapshot slice")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--export", default=None)
    a = ap.parse_args(argv)
    if a.export:
        return export(os.path.abspath(a.export))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    print(f"Slice demo (synthetic only) at http://127.0.0.1:{srv.server_address[1]}/  (Ctrl-C to stop)", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
