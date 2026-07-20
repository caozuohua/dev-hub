from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import typer

from .config import load_settings
from .discovery import discover as discover_projects
from .registry import add_project, load_registry, validate_registry

app = typer.Typer(help="Local-only catalog and health dashboard for development projects")


def _settings() -> Any:
    return load_settings(os.getenv("DEV_HUB_CONFIG", "config.yaml"))


def _emit(value: Any, json_output: bool = False) -> None:
    if json_output:
        typer.echo(json.dumps(value, ensure_ascii=False, indent=2, default=str))
    else:
        typer.echo(json.dumps(value, ensure_ascii=False, default=str))


@app.command("list")
def list_projects(json_output: bool = typer.Option(False, "--json")) -> None:
    registry = load_registry(_settings())
    _emit(registry.model_dump(mode="json"), json_output)


@app.command()
def discover(json_output: bool = typer.Option(False, "--json")) -> None:
    values = [item.model_dump(mode="json") for item in discover_projects(_settings())]
    _emit({"candidates": values}, json_output)


@app.command()
def validate(json_output: bool = typer.Option(False, "--json")) -> None:
    result = validate_registry(_settings())
    _emit(result, json_output)
    if not result["valid"]:
        raise typer.Exit(1)


@app.command()
def add(
    path: Path,
    project_id: str | None = typer.Option(None, "--id"),
    name: str | None = typer.Option(None, "--name"),
    category: str = typer.Option("other", "--category"),
    json_output: bool = typer.Option(False, "--json"),
) -> None:
    project = add_project(
        _settings(), path, project_id=project_id, name=name, category=category
    )
    _emit({"status": "registered", "project": project.model_dump(mode="json")}, json_output)


@app.command()
def serve(
    host: str | None = typer.Option(None, "--host"),
    port: int | None = typer.Option(None, "--port", min=1, max=65535),
    open_browser: bool = typer.Option(True, "--open/--no-open"),
) -> None:
    from .web import serve as run_server

    run_server(_settings(), host=host, port=port, open_browser=open_browser)


if __name__ == "__main__":
    app()
