from __future__ import annotations

import json
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from .config import Settings
from .discovery import discover
from .registry import load_registry
from .status import project_status

ASSET_DIR = Path(__file__).parent / "assets"
LOCAL_HOSTS = {"127.0.0.1", "localhost", "[::1]", "::1"}


class HubServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address: tuple[str, int], settings: Settings) -> None:
        self.settings = settings
        super().__init__(address, HubRequestHandler)


class HubRequestHandler(BaseHTTPRequestHandler):
    server: HubServer

    def log_message(self, _format: str, *_args: Any) -> None:
        return

    def _host_allowed(self) -> bool:
        host = self.headers.get("Host", "").rsplit(":", 1)[0].casefold()
        return host in LOCAL_HOSTS

    def _headers(self, content_type: str) -> None:
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "connect-src 'self'; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'",
        )

    def _json(self, value: Any, status: HTTPStatus = HTTPStatus.OK) -> None:
        data = json.dumps(value, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(status)
        self._headers("application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _asset(self, filename: str, content_type: str) -> None:
        try:
            data = (ASSET_DIR / filename).read_bytes()
        except OSError:
            self._json({"error": "not found"}, HTTPStatus.NOT_FOUND)
            return
        self.send_response(HTTPStatus.OK)
        self._headers(content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _projects(self) -> list[dict[str, Any]]:
        registry = load_registry(self.server.settings)
        with ThreadPoolExecutor(max_workers=min(8, max(1, len(registry.projects)))) as pool:
            return list(
                pool.map(
                    lambda project: project_status(self.server.settings, project),
                    registry.projects,
                )
            )

    def do_GET(self) -> None:
        if not self._host_allowed():
            self._json({"error": "local host required"}, HTTPStatus.FORBIDDEN)
            return
        if self.path == "/":
            self._asset("index.html", "text/html; charset=utf-8")
        elif self.path == "/app.css":
            self._asset("app.css", "text/css; charset=utf-8")
        elif self.path == "/app.js":
            self._asset("app.js", "application/javascript; charset=utf-8")
        elif self.path == "/api/projects":
            self._json({"projects": self._projects()})
        elif self.path == "/api/discovery":
            candidates = [
                item.model_dump(mode="json")
                for item in discover(self.server.settings)
                if not item.registered
            ]
            self._json({"candidates": candidates})
        elif self.path == "/api/healthz":
            self._json({"status": "ok", "mode": "read-only"})
        else:
            self._json({"error": "not found"}, HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        self._json({"error": "web console is read-only"}, HTTPStatus.METHOD_NOT_ALLOWED)


def create_server(
    settings: Settings, *, host: str | None = None, port: int | None = None
) -> HubServer:
    bind_host = host or settings.web.host
    bind_port = port if port is not None else settings.web.port
    if bind_host not in LOCAL_HOSTS:
        raise ValueError("Dev Hub may only bind to loopback")
    return HubServer((bind_host, bind_port), settings)


def serve(
    settings: Settings,
    *,
    host: str | None = None,
    port: int | None = None,
    open_browser: bool = True,
) -> None:
    server = create_server(settings, host=host, port=port)
    raw_host, bind_port = server.server_address[:2]
    bind_host = raw_host.decode("ascii") if isinstance(raw_host, bytes) else raw_host
    url = f"http://{bind_host}:{bind_port}/"
    print(f"Dev Hub: {url}")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
