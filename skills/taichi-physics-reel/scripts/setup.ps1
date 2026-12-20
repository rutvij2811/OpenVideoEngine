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
    uv venv $Venv --python 3.12
    uv pip install --python (Join-Path $Venv "Scripts\python.exe") taichi==1.7.4 numpy==1.26.4 pillow==13.0.0
} else {
    python -m venv $Venv
    & (Join-Path $Venv "Scripts\python.exe") -m pip install taichi==1.7.4 numpy==1.26.4 pillow==13.0.0
}
Write-Host "Installed isolated Python environment (3.12)!" -ForegroundColor Green
