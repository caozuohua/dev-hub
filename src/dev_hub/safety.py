from __future__ import annotations

from pathlib import Path

from pathspec import PathSpec

from .config import Settings


def load_ignore(settings: Settings) -> PathSpec:
    if not settings.paths.ignore.exists():
        return PathSpec.from_lines("gitwildmatch", [])
    return PathSpec.from_lines(
        "gitwildmatch", settings.paths.ignore.read_text(encoding="utf-8").splitlines()
    )


def is_relative_to(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def is_protected(settings: Settings, path: Path) -> bool:
    return any(is_relative_to(path, root) for root in settings.safety.protected_roots)


def assert_manageable(settings: Settings, path: Path) -> Path:
    resolved = path.resolve()
    if is_protected(settings, resolved):
        raise ValueError("protected roots cannot be discovered or registered")
    return resolved
