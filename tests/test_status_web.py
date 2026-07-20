from __future__ import annotations

import http.client
import json
import socket
from collections.abc import Iterator
from contextlib import contextmanager
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from dev_hub.config import Settings
from dev_hub.models import HealthConfig
from dev_hub.registry import add_project
from dev_hub.status import health_status
from dev_hub.web import create_server


def test_tcp_health_check_uses_loopback_only() -> None:
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen()
    port = listener.getsockname()[1]
    try:
        assert health_status(HealthConfig(type="tcp", host="127.0.0.1", port=port))[
            "state"
        ] == "online"
        assert health_status(HealthConfig(type="tcp", host="192.0.2.1", port=80))[
            "state"
        ] == "blocked"
    finally:
        listener.close()


def test_web_refuses_non_loopback_binding(settings: Settings) -> None:
    with pytest.raises(ValueError, match="only bind to loopback"):
        create_server(settings, host="0.0.0.0")


@contextmanager
def running_server(settings: Settings) -> Iterator[str]:
    server = create_server(settings, port=0)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_web_lists_projects_and_is_read_only(settings: Settings) -> None:
    project_path = settings.scan_roots[0] / "synthetic-tool"
    project_path.mkdir()
    add_project(settings, project_path, category="tool")

    with running_server(settings) as url:
        with urlopen(f"{url}/api/projects", timeout=3) as response:
            payload = json.loads(response.read())
            assert response.headers["X-Frame-Options"] == "DENY"
        assert payload["projects"][0]["id"] == "synthetic-tool"
        assert payload["projects"][0]["display_name"] == "synthetic-tool"
        assert "description" not in payload["projects"][0]

        request = Request(f"{url}/api/projects", data=b"{}", method="POST")
        with pytest.raises(HTTPError) as error:
            urlopen(request, timeout=3)
        assert error.value.code == 405


def test_web_rejects_unexpected_host(settings: Settings) -> None:
    with running_server(settings) as url:
        port = int(url.rsplit(":", 1)[1])
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
        connection.request("GET", "/api/healthz", headers={"Host": "evil.example"})
        response = connection.getresponse()
        assert response.status == 403
        response.read()
        connection.close()
