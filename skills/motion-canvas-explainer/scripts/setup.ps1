param([string]$ToolsRoot = $env:VE_TOOLS_ROOT)
$ErrorActionPreference = "Stop"
$SkillDir = Split-Path -Parent $PSScriptRoot
$ExDir = Join-Path $SkillDir "examples"
if ($ToolsRoot) {
    $env:npm_config_cache = Join-Path $ToolsRoot "cache\npm"
    $env:PLAYWRIGHT_BROWSERS_PATH = Join-Path $ToolsRoot "playwright"
}
if (-not (Get-Command node -ErrorAction SilentlyContinue)) { throw "Node.js 20+ is required" }
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) { throw "FFmpeg is required on PATH" }
npm --prefix $ExDir install --no-audit --no-fund
Write-Host "Installed npm dependencies cleanly!" -ForegroundColor Green
