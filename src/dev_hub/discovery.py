from __future__ import annotations

from pathlib import Path

from .config import Settings
from .models import DiscoveryCandidate
from .registry import load_registry, slugify
from .safety import is_protected, load_ignore

STACK_MARKERS = {
    "python": ("pyproject.toml", "requirements.txt"),
    "node": ("package.json",),
    "go": ("go.mod",),
    "rust": ("Cargo.toml",),
    "docker": ("Dockerfile", "docker-compose.yml", "compose.yaml"),
    "static-web": ("index.html",),
}


def _detected_stack(path: Path) -> list[str]:
    return [
        stack
        for stack, markers in STACK_MARKERS.items()
        if any((path / marker).exists() for marker in markers)
    ]


def discover(settings: Settings) -> list[DiscoveryCandidate]:
    ignore = load_ignore(settings)
    registry = load_registry(settings)
    registered = {str(project.path.resolve()).casefold() for project in registry.projects}
    candidates: list[DiscoveryCandidate] = []
    for root in settings.scan_roots:
        if not root.is_dir() or is_protected(settings, root):
            continue
        for child in sorted(root.iterdir(), key=lambda value: value.name.casefold()):
            relative = f"{child.name}/"
            if ignore.match_file(relative) or is_protected(settings, child):
                continue
            if not child.is_dir():
                continue
            candidates.append(
                DiscoveryCandidate(
                    id=slugify(child.name),
                    name=child.name,
                    path=child.resolve(),
                    registered=str(child.resolve()).casefold() in registered,
                    has_manifest=any(
                        (child / filename).is_file()
                        for filename in {settings.discovery.manifest_name, ".dev-hub.yaml"}
                    ),
                    has_git=(child / ".git").exists(),
                    detected_stack=_detected_stack(child),
                )
            )
    return candidates
