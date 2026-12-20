param([string]$ToolsRoot = $env:VE_TOOLS_ROOT)
$ErrorActionPreference = "Stop"
$SkillDir = Split-Path -Parent $PSScriptRoot
$ExDir = Join-Path $SkillDir "examples"
if ($ToolsRoot) {
    $env:npm_config_cache = Join-Path $ToolsRoot "cache\npm"
    $env:UV_CACHE_DIR = Join-Path $ToolsRoot "cache\uv"
    $env:PIP_CACHE_DIR = Join-Path $ToolsRoot "cache\pip"
}
npm --prefix $ExDir install --no-audit --no-fund
if (Get-Command uv -ErrorAction SilentlyContinue) {
    uv venv (Join-Path $ExDir ".venv") --python 3.12
    uv pip install --python (Join-Path $ExDir ".venv\Scripts\python.exe") moderngl==5.13.0 glcontext==3.3.0 numpy==2.5.5
} else {
    python -m venv (Join-Path $ExDir ".venv")
    & (Join-Path $ExDir ".venv\Scripts\python.exe") -m pip install moderngl==5.13.0 glcontext==3.3.0 numpy==2.5.5
}
Write-Host "Setup complete for shader-takumi-hybrid!" -ForegroundColor Green
