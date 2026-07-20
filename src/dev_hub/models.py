from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator


class LinkConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    homepage: str | None = None
    dashboard: str | None = None
    documentation: str | None = None
    repository: str | None = None


class HealthConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["none", "http", "tcp"] = "none"
    url: HttpUrl | None = None
    host: str | None = None
    port: int | None = Field(default=None, ge=1, le=65535)
    timeout_seconds: float = Field(default=3, gt=0, le=30)

    @model_validator(mode="after")
    def validate_target(self) -> HealthConfig:
        if self.type == "http" and self.url is None:
            raise ValueError("http health checks require url")
        if self.type == "tcp" and (self.host is None or self.port is None):
            raise ValueError("tcp health checks require host and port")
        return self


class RuntimeConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["none", "manual", "scheduled-task", "docker", "remote", "static"] = "none"
    name: str | None = None


class Project(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: Literal[1] = 1
    id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    name: str | None = Field(default=None, min_length=1, max_length=80)
    category: str = Field(min_length=1, max_length=40)
    visibility: Literal["private", "public"] = "private"
    level: Literal["L0", "L1", "L2", "L3"] = "L0"
    path: Path
    description: str | None = Field(default=None, max_length=240)
    links: LinkConfig = Field(default_factory=LinkConfig)
    health: HealthConfig = Field(default_factory=HealthConfig)
    runtime: RuntimeConfig = Field(default_factory=RuntimeConfig)


class ProjectManifest(BaseModel):
    """Project-owned manifest; path is supplied by the registry boundary."""

    model_config = ConfigDict(extra="forbid")

    version: Literal[1] = 1
    id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    name: str | None = Field(default=None, min_length=1, max_length=80)
    category: str = Field(min_length=1, max_length=40)
    visibility: Literal["private", "public"] = "private"
    level: Literal["L0", "L1", "L2", "L3"] = "L0"
    description: str | None = Field(default=None, max_length=240)
    links: LinkConfig = Field(default_factory=LinkConfig)
    health: HealthConfig = Field(default_factory=HealthConfig)
    runtime: RuntimeConfig = Field(default_factory=RuntimeConfig)

    def with_path(self, path: Path) -> Project:
        return Project(path=path, **self.model_dump())


class Registry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: Literal[1] = 1
    projects: list[Project] = Field(default_factory=list)

    @model_validator(mode="after")
    def unique_ids_and_paths(self) -> Registry:
        ids = [project.id for project in self.projects]
        paths = [str(project.path.resolve()).casefold() for project in self.projects]
        if len(ids) != len(set(ids)):
            raise ValueError("project ids must be unique")
        if len(paths) != len(set(paths)):
            raise ValueError("project paths must be unique")
        return self


class DiscoveryCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    path: Path
    registered: bool
    has_manifest: bool
    has_git: bool
    detected_stack: list[str] = Field(default_factory=list)


class AuditEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    action: str
    status: Literal["started", "complete", "failed"]
    target_id: str
    target_hash: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
