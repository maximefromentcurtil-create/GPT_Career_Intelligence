"""Local, read-only job-search dashboard. Run from any working directory."""

from __future__ import annotations

import argparse
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

sys.dont_write_bytecode = True
from data import snapshot


ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
}
HERE = Path(__file__).resolve().parent


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        path = urlsplit(self.path).path
        try:
            if path == "/api/jobs":
                payload = json.dumps(snapshot(), ensure_ascii=False).encode("utf-8")
                self.respond(200, "application/json; charset=utf-8", payload)
            elif path in ASSETS:
                name, content_type = ASSETS[path]
                self.respond(200, content_type, (HERE / name).read_bytes())
            else:
                self.respond(404, "text/plain; charset=utf-8", b"Not found")
        except (OSError, ValueError) as exc:
            payload = json.dumps({"error": str(exc)}, ensure_ascii=False).encode("utf-8")
            self.respond(500, "application/json; charset=utf-8", payload)

    def respond(self, status: int, content_type: str, payload: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(payload)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    address = ("127.0.0.1", args.port)
    server = ThreadingHTTPServer(address, Handler)
    print(f"Job dashboard: http://127.0.0.1:{args.port}/", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
