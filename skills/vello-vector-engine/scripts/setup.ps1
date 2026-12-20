param([string]$ToolsRoot = $env:VE_TOOLS_ROOT)
$ErrorActionPreference = "Stop"
$SkillDir = Split-Path -Parent $PSScriptRoot
$ExDir = Join-Path $SkillDir "examples"
if ($ToolsRoot) {
    $env:CARGO_HOME = Join-Path $ToolsRoot "cargo"
    $env:CARGO_TARGET_DIR = Join-Path $ToolsRoot "cargo-target"
    New-Item -ItemType Directory -Force -Path $env:CARGO_HOME, $env:CARGO_TARGET_DIR | Out-Null
}
if (-not (Get-Command cargo -ErrorAction SilentlyContinue)) { throw "Rust/Cargo is required (https://rustup.rs)" }
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) { throw "FFmpeg is required on PATH" }
cargo build --release --manifest-path (Join-Path $ExDir "Cargo.toml")
Write-Host "Built vello-canary release binary!" -ForegroundColor Green
