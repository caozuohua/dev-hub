from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field


class PathsConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    registry: Path = Path("registry/projects.yaml")
    ignore: Path = Path(".devhubignore")
    audit: Path = Path("data/audit.jsonl")
    writer_lock: Path = Path("data/registry")


class DiscoveryConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_depth: Literal[1] = 1
    manifest_name: str = ".dev-hub.yml"


class WebConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    host: str = "127.0.0.1"
    port: int = Field(default=8790, ge=1, le=65535)
    refresh_seconds: int = Field(default=15, ge=5, le=300)


class SafetyConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    protected_roots: list[Path] = Field(default_factory=list)


class GitConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    timeout_seconds: int = Field(default=3, ge=1, le=30)


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: Literal[1] = 1
    root: Path
    scan_roots: list[Path]
    paths: PathsConfig = Field(default_factory=PathsConfig)
    discovery: DiscoveryConfig = Field(default_factory=DiscoveryConfig)
    web: WebConfig = Field(default_factory=WebConfig)
    safety: SafetyConfig = Field(default_factory=SafetyConfig)
    git: GitConfig = Field(default_factory=GitConfig)

    def resolve_paths(self) -> Settings:
        def resolve(path: Path) -> Path:
            return path.resolve() if path.is_absolute() else (self.root / path).resolve()

        self.scan_roots = [resolve(path) for path in self.scan_roots]
        self.paths = PathsConfig(**{key: resolve(value) for key, value in self.paths})
        self.safety.protected_roots = [
            resolve(path) for path in self.safety.protected_roots
        ]
        return self


@lru_cache(maxsize=4)
def load_settings(config_path: str | Path = "config.yaml") -> Settings:
    path = Path(config_path).resolve()
    with path.open("r", encoding="utf-8") as handle:
        raw = yaml.safe_load(handle) or {}
    return Settings(root=path.parent, **raw).resolve_paths()
