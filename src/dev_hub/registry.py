from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
import uuid
from pathlib import Path
from typing import Any

import yaml

from .config import Settings
from .locking import writer_lock
from .models import AuditEvent, Project, ProjectManifest, Registry
from .safety import assert_manageable


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")
    return slug or "project"


def load_registry(settings: Settings) -> Registry:
    if not settings.paths.registry.exists():
        return Registry()
    with settings.paths.registry.open("r", encoding="utf-8") as handle:
        raw = yaml.safe_load(handle) or {}
    return Registry.model_validate(raw)


def load_project_manifest(settings: Settings, project_path: Path) -> Project | None:
    candidates = [project_path / settings.discovery.manifest_name]
    legacy = project_path / ".dev-hub.yaml"
    if legacy not in candidates:
        candidates.append(legacy)
    manifest_path = next((path for path in candidates if path.is_file()), None)
    if manifest_path is None:
        return None
    with manifest_path.open("r", encoding="utf-8") as handle:
        raw = yaml.safe_load(handle) or {}
    return ProjectManifest.model_validate(raw).with_path(project_path)


def inferred_project(
    path: Path,
    *,
    project_id: str | None = None,
    name: str | None = None,
    category: str = "other",
) -> Project:
    return Project(
        id=project_id or slugify(path.name),
        name=name,
        category=category,
        path=path,
    )


def _path_hash(path: Path) -> str:
    return hashlib.sha256(str(path.resolve()).casefold().encode()).hexdigest()


def _append_audit(settings: Settings, event: AuditEvent) -> None:
    settings.paths.audit.parent.mkdir(parents=True, exist_ok=True)
    with settings.paths.audit.open("a", encoding="utf-8") as handle:
        handle.write(event.model_dump_json() + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def _write_registry(settings: Settings, registry: Registry) -> None:
    settings.paths.registry.parent.mkdir(parents=True, exist_ok=True)
    payload = yaml.safe_dump(
        registry.model_dump(mode="json", exclude_none=True),
        allow_unicode=True,
        sort_keys=False,
    )
    descriptor, temporary_name = tempfile.mkstemp(
        prefix="projects-", suffix=".yaml.tmp", dir=settings.paths.registry.parent
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_name, settings.paths.registry)
    finally:
        Path(temporary_name).unlink(missing_ok=True)


def _event(action: str, status: str, project: Project) -> AuditEvent:
    return AuditEvent(
        id=uuid.uuid4().hex,
        action=action,
        status=status,  # type: ignore[arg-type]
        target_id=project.id,
        target_hash=_path_hash(project.path),
    )


def add_project(
    settings: Settings,
    path: Path,
    *,
    project_id: str | None = None,
    name: str | None = None,
    category: str = "other",
) -> Project:
    resolved = assert_manageable(settings, path)
    if not resolved.is_dir():
        raise ValueError("project path must be an existing directory")
    project = load_project_manifest(settings, resolved) or inferred_project(
        resolved, project_id=project_id, name=name, category=category
    )
    with writer_lock(settings.paths.writer_lock):
        _append_audit(settings, _event("registry.add", "started", project))
        try:
            registry = load_registry(settings)
            registry.projects.append(project)
            validated = Registry.model_validate(registry.model_dump())
            _write_registry(settings, validated)
        except Exception:
            _append_audit(settings, _event("registry.add", "failed", project))
            raise
        _append_audit(settings, _event("registry.add", "complete", project))
    return project


def validate_registry(settings: Settings) -> dict[str, Any]:
    registry = load_registry(settings)
    missing = [project.id for project in registry.projects if not project.path.is_dir()]
    protected = [
        project.id
        for project in registry.projects
        if any(
            project.path.resolve().is_relative_to(root.resolve())
            for root in settings.safety.protected_roots
        )
    ]
    return {
        "valid": not missing and not protected,
        "projects": len(registry.projects),
        "missing_paths": missing,
        "protected_paths": protected,
    }


def read_audit_tail(settings: Settings, limit: int = 20) -> list[dict[str, Any]]:
    if not settings.paths.audit.exists():
        return []
    lines = settings.paths.audit.read_text(encoding="utf-8").splitlines()[-limit:]
    values: list[dict[str, Any]] = []
    for line in lines:
        try:
            raw = json.loads(line)
        except json.JSONDecodeError:
            continue
        values.append(
            {
                "action": raw.get("action"),
                "status": raw.get("status"),
                "target_id": raw.get("target_id"),
                "created_at": raw.get("created_at"),
            }
        )
    return values
