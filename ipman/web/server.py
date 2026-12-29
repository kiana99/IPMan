"""Loopback-only HTTP server, using the Python standard library."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from urllib.parse import urlsplit
from ..core.operations import OPERATIONS

ASSETS = {"/": ("index.html", "text/html"), "/style.css": ("style.css", "text/css"),
          "/app.js": ("app.js", "text/javascript")}


class Handler(BaseHTTPRequestHandler):
    def send_data(self, status, data, mime):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, status, result):
        self.send_data(status, json.dumps(result).encode(), "application/json")

    def valid_host(self):
        port = self.server.server_port
        return self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}")

    def do_GET(self):
        if not self.valid_host():
            self.send_json(403, {"error": "Use the local IPMan URL"})
            return
        asset = ASSETS.get(urlsplit(self.path).path)
        if asset is None:
            self.send_json(404, {"error": "Not found"})
            return
        name, mime = asset
        self.send_data(200, files("ipman.web").joinpath("static").joinpath(name).read_bytes(), mime)

    def do_POST(self):
        if not self.valid_host() or self.headers.get("Origin") not in (
            None, f"http://127.0.0.1:{self.server.server_port}", f"http://localhost:{self.server.server_port}"
        ):
            self.send_json(403, {"error": "Use the local IPMan URL"})
            return
        operation = OPERATIONS.get(urlsplit(self.path).path.removeprefix("/api/"))
        if not self.path.startswith("/api/") or operation is None:
            self.send_json(404, {"error": "Unknown operation"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 65536 or self.headers.get_content_type() != "application/json":
                raise ValueError("expected a JSON request of at most 64 KiB")
            args = json.loads(self.rfile.read(length))
            if not isinstance(args, dict):
                raise ValueError("expected an object")
            result = operation(**args)
            # Preserve IPv6 integer precision in JavaScript without altering CLI JSON.
            def safe(value):
                if isinstance(value, bool):
                    return value
                if isinstance(value, int) and abs(value) > 2**53 - 1:
                    return str(value)
                if isinstance(value, dict):
                    return {k: safe(v) for k, v in value.items()}
                return value
            self.send_json(200, safe(result))
        except (ValueError, TypeError, AttributeError, OverflowError) as exc:
            self.send_json(400, {"error": str(exc)})

    def log_message(self, fmt, *args):
        pass


def serve(port=8080):
    if not 0 <= port <= 65535:
        raise ValueError("port must be between 0 and 65535")
    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        print(f"IPMan: http://127.0.0.1:{server.server_port} (Ctrl+C to stop)", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
