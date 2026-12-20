param([string]$ToolsRoot = $env:VE_TOOLS_ROOT)
$ErrorActionPreference = "Stop"
$SkillDir = Split-Path -Parent $PSScriptRoot
$ExDir = Join-Path $SkillDir "examples"
if ($ToolsRoot) {
    $env:UV_CACHE_DIR = Join-Path $ToolsRoot "cache\uv"
    $env:UV_PYTHON_INSTALL_DIR = Join-Path $ToolsRoot "python"
    $env:PIP_CACHE_DIR = Join-Path $ToolsRoot "cache\pip"
}
$Venv = Join-Path $ExDir ".venv"
if (Get-Command uv -ErrorAction SilentlyContinue) {
    uv venv $Venv --python 3.14
    uv pip install --python (Join-Path $Venv "Scripts\python.exe") moderngl==5.13.0 glcontext==3.3.0 numpy==2.5.5 pillow==13.0.0
} else {
    python -m venv $Venv
    & (Join-Path $Venv "Scripts\python.exe") -m pip install moderngl==5.13.0 glcontext==3.3.0 numpy==2.5.5 pillow==13.0.0
}
Write-Host "Installed isolated Python environment (3.14)!" -ForegroundColor Green
