$ErrorActionPreference = 'Stop'

$projectRoot = Split-Path -Parent $PSScriptRoot

uv run --project $projectRoot ruff check $projectRoot
uv run --project $projectRoot mypy (Join-Path $projectRoot 'src')
uv run --project $projectRoot pytest -q
uv run --project $projectRoot dev-hub validate --json
