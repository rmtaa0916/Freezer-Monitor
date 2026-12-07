"""Public health-only staging service. No camera, secret, or session endpoints."""
import json
import os
import shutil
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.metadata import version, PackageNotFoundError

def health():
    try:
        cli_version = version("mi-home-cli")
    except PackageNotFoundError:
        cli_version = None
    ready = bool(cli_version == "0.1.3" and shutil.which("mi"))
    return {"status": "STAGING_READY" if ready else "DEPENDENCY_MISSING",
            "cli_version": cli_version,
            "camera_authorized": False,
            "monitoring_enabled": False,
            "fresh_frame_verified": False}

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path not in ("/", "/health"):
            self.send_error(404)
            return
        result = health()
        data = json.dumps(result, separators=(",", ":")).encode()
        self.send_response(200 if result["status"] == "STAGING_READY" else 503)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)
    def log_message(self, fmt, *args):
        pass

if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "10000"))), Handler).serve_forever()
