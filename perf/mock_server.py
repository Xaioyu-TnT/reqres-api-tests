"""Minimal ReqRes-compatible local stub for repeatable performance smoke runs.

This is NOT a replacement for the public ReqRes service. It exists because the
shared public demo rate-limited a 5-user Locust run (429s); the stub lets us
exercise the Locust harness and produce deterministic results without spending
shared quota. See perf/README.md for the public-demo run and its limitations.

Run:
    python perf/mock_server.py --host 127.0.0.1 --port 18080
"""
from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

USERS = [
    {
        "id": idx,
        "email": f"user{idx}@example.test",
        "first_name": f"User{idx}",
        "last_name": "Demo",
        "avatar": f"https://example.test/avatar/{idx}.png",
    }
    for idx in range(1, 13)
]


class ReqResStubHandler(BaseHTTPRequestHandler):
    server_version = "ReqResStub/1.0"

    def log_message(self, fmt, *args):
        return  # keep Locust output readable

    def _send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"

        if path == "/health":
            return self._send_json(200, {"status": "ok"})

        if path == "/api/users":
            page = int(parse_qs(parsed.query).get("page", ["1"])[0])
            per_page = 6
            start = (page - 1) * per_page
            return self._send_json(
                200,
                {
                    "page": page,
                    "per_page": per_page,
                    "total": len(USERS),
                    "total_pages": (len(USERS) + per_page - 1) // per_page,
                    "data": USERS[start:start + per_page],
                },
            )

        if path.startswith("/api/users/"):
            try:
                user_id = int(path.rsplit("/", 1)[1])
            except ValueError:
                return self._send_json(404, {})
            user = next((u for u in USERS if u["id"] == user_id), None)
            if user is None:
                return self._send_json(404, {})
            return self._send_json(200, {"data": user})

        return self._send_json(404, {})

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        if path != "/api/login":
            return self._send_json(404, {})

        length = int(self.headers.get("Content-Length", "0") or "0")
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(raw)
        except (TypeError, ValueError):
            return self._send_json(400, {"error": "Invalid JSON"})

        if not payload.get("password"):
            return self._send_json(400, {"error": "Missing password"})
        return self._send_json(200, {"token": "local-stub-token"})


def make_server(host: str = "127.0.0.1", port: int = 18080) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), ReqResStubHandler)


def main():
    parser = argparse.ArgumentParser(description="Local ReqRes-compatible stub")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=18080)
    args = parser.parse_args()
    server = make_server(args.host, args.port)
    print(f"ReqRes stub listening on http://{args.host}:{args.port}/api")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
