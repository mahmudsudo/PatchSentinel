"""Small standard-library HTTP server for the PatchSentinel demo."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path

from .agent import analyze_with_agent
from .futureagi import evaluate_report

WEB_ROOT = Path(__file__).resolve().parent.parent / "web"


class Handler(BaseHTTPRequestHandler):
    server_version = "PatchSentinel/0.1"

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            page = WEB_ROOT / "index.html"
            if not page.is_file():
                self._send(500, b"Demo UI is missing", "text/plain; charset=utf-8")
                return
            self._send(200, page.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/healthz":
            self._send(200, b'{"status":"ok","service":"patchsentinel"}', "application/json")
        else:
            self._send(404, b'{"error":"not found"}', "application/json")

    def do_POST(self) -> None:
        if self.path != "/api/analyze":
            self._send(404, b'{"error":"not found"}', "application/json")
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 1_000_000:
                raise ValueError("Request body must be between 1 byte and 1 MB.")
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise ValueError("Request body must be a JSON object.")
            log = payload.get("log")
            if not isinstance(log, str) or not log.strip():
                raise ValueError("Provide a non-empty CI log string.")
            use_ai = payload.get("use_ai", False) is True
            report, agent_mode = analyze_with_agent(log, use_ai=use_ai)
            try:
                evaluations = {"available": True, "checks": evaluate_report(report)}
            except RuntimeError as exc:
                evaluations = {"available": False, "reason": str(exc)}
            except Exception as exc:
                evaluations = {"available": False, "reason": f"Evaluation failed: {type(exc).__name__}"}
            result = report.to_dict()
            result["futureagi"] = evaluations
            result["agent_mode"] = agent_mode
            body = json.dumps(result).encode("utf-8")
            self._send(200, body, "application/json; charset=utf-8")
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            body = json.dumps({"error": str(exc)}).encode("utf-8")
            self._send(400, body, "application/json; charset=utf-8")

    def log_message(self, fmt: str, *args) -> None:
        # Keep logs useful without echoing submitted CI output.
        super().log_message(fmt, *args)


def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"PatchSentinel listening on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
