from __future__ import annotations

import json

import pytest
import yaml
from pydantic import ValidationError

from dev_hub.config import Settings
from dev_hub.discovery import discover
from dev_hub.registry import add_project, load_project_manifest, load_registry, validate_registry


def test_discovery_honors_ignore_and_protected_roots(settings: Settings) -> None:
    root = settings.scan_roots[0]
    visible = root / "visible-agent"
    visible.mkdir()
    (visible / "pyproject.toml").write_text("[project]", encoding="utf-8")
    (root / "archive-backups").mkdir()
    (root / "model-cache").mkdir()
    settings.paths.ignore.write_text(
        "private-archive/\n*-backups/\nmodel-cache/\n!visible-agent/\n", encoding="utf-8"
    )

    values = discover(settings)

    assert [item.name for item in values] == ["visible-agent"]
    assert values[0].detected_stack == ["python"]
    assert values[0].registered is False


def test_add_project_uses_manifest_and_appends_audit(settings: Settings) -> None:
    path = settings.scan_roots[0] / "example-agent"
    path.mkdir()
    (path / settings.discovery.manifest_name).write_text(
        yaml.safe_dump(
            {
                "version": 1,
                "id": "example-agent",
                "name": "Example Agent",
                "category": "agent",
                "visibility": "private",
                "health": {"type": "none"},
                "runtime": {"type": "manual"},
            }
        ),
        encoding="utf-8",
    )

    project = add_project(settings, path)

    assert project.id == "example-agent"
    assert load_registry(settings).projects[0].path == path.resolve()
    events = [json.loads(line) for line in settings.paths.audit.read_text().splitlines()]
    assert [(event["action"], event["status"]) for event in events] == [
        ("registry.add", "started"),
        ("registry.add", "complete"),
    ]
    assert all("path" not in event for event in events)


def test_add_project_rejects_protected_root(settings: Settings) -> None:
    with pytest.raises(ValueError, match="protected roots"):
        add_project(settings, settings.safety.protected_roots[0])
    assert not settings.paths.audit.exists()


def test_manifest_rejects_unknown_secret_field(settings: Settings) -> None:
    path = settings.scan_roots[0] / "unsafe-project"
    path.mkdir()
    (path / settings.discovery.manifest_name).write_text(
        yaml.safe_dump(
            {
                "version": 1,
                "id": "unsafe-project",
                "name": "Unsafe",
                "category": "test",
                "visibility": "private",
                "token": "synthetic-token-only",
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValidationError):
        load_project_manifest(settings, path)


def test_validate_registry_reports_healthy_state(settings: Settings) -> None:
    assert validate_registry(settings) == {
        "valid": True,
        "projects": 0,
        "missing_paths": [],
        "protected_paths": [],
    }


def test_manifest_name_and_description_are_optional(settings: Settings) -> None:
    path = settings.scan_roots[0] / "folder-name-is-title"
    path.mkdir()
    (path / settings.discovery.manifest_name).write_text(
        yaml.safe_dump(
            {
                "version": 1,
                "id": "folder-name-is-title",
                "category": "tool",
                "visibility": "private",
            }
        ),
        encoding="utf-8",
    )

    project = load_project_manifest(settings, path)

    assert project is not None
    assert project.name is None
    assert project.description is None
