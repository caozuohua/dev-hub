from __future__ import annotations

import socket
import subprocess
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from .config import Settings
from .models import HealthConfig, Project

LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}


def _git_command(settings: Settings, path: Path, arguments: list[str]) -> str | None:
    try:
        completed = subprocess.run(
            ["git", "-C", str(path), *arguments],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=settings.git.timeout_seconds,
            check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return completed.stdout.strip() if completed.returncode == 0 else None


def git_status(settings: Settings, path: Path) -> dict[str, Any]:
    if not (path / ".git").exists():
        return {"repository": False, "branch": None, "dirty": None, "last_commit": None}
    branch = _git_command(settings, path, ["branch", "--show-current"])
    porcelain = _git_command(settings, path, ["status", "--porcelain"])
    last_commit = _git_command(settings, path, ["log", "-1", "--format=%cI"])
    return {
        "repository": True,
        "branch": branch or "detached",
        "dirty": len(porcelain.splitlines()) if porcelain is not None else None,
        "last_commit": last_commit,
    }


def health_status(health: HealthConfig) -> dict[str, Any]:
    if health.type == "none":
        return {"state": "unmonitored", "latency_ms": None}
    host = health.host
    if health.type == "http" and health.url is not None:
        parsed = urlparse(str(health.url))
        host = parsed.hostname
    if host not in LOOPBACK_HOSTS:
        return {"state": "blocked", "latency_ms": None}
    started = time.perf_counter()
    try:
        if health.type == "tcp" and health.host and health.port:
            with socket.create_connection(
                (health.host, health.port), timeout=health.timeout_seconds
            ):
                pass
        elif health.type == "http" and health.url is not None:
            request = Request(str(health.url), method="GET")
            with urlopen(request, timeout=health.timeout_seconds) as response:
                if response.status >= 400:
                    raise OSError("unhealthy HTTP response")
                response.read(1)
        else:
            return {"state": "invalid", "latency_ms": None}
    except (OSError, TimeoutError):
        return {"state": "offline", "latency_ms": None}
    return {
        "state": "online",
        "latency_ms": int((time.perf_counter() - started) * 1000),
    }


def project_status(settings: Settings, project: Project) -> dict[str, Any]:
    return {
        **project.model_dump(mode="json", exclude_none=True),
        "display_name": project.name or project.path.name,
        "git": git_status(settings, project.path),
        "health_status": health_status(project.health),
    }
