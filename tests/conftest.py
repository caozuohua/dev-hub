from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from dev_hub.config import PathsConfig, SafetyConfig, Settings


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    projects = tmp_path / "projects"
    projects.mkdir()
    protected = projects / "private-archive"
    protected.mkdir()
    value = Settings(
        root=tmp_path,
        scan_roots=[projects],
        paths=PathsConfig(
            registry=Path("registry/projects.yaml"),
            ignore=Path(".devhubignore"),
            audit=Path("data/audit.jsonl"),
            writer_lock=Path("data/registry"),
        ),
        safety=SafetyConfig(protected_roots=[protected]),
    ).resolve_paths()
    value.paths.registry.parent.mkdir(parents=True)
    value.paths.registry.write_text(
        yaml.safe_dump({"version": 1, "projects": []}), encoding="utf-8"
    )
    value.paths.ignore.write_text("private-archive/\n*-backups/\n", encoding="utf-8")
    return value
