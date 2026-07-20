$ErrorActionPreference = 'Stop'

$projectRoot = Split-Path -Parent $PSScriptRoot
$env:DEV_HUB_CONFIG = Join-Path $projectRoot 'config.yaml'

uv run --project $projectRoot dev-hub serve --open

exit $LASTEXITCODE
