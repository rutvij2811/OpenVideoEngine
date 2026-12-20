param([string]$Out, [string]$Audio)
$ErrorActionPreference = "Stop"
$SkillDir = Split-Path -Parent $PSScriptRoot
$ExDir = Join-Path $SkillDir "examples"
$OutDir = Join-Path $SkillDir "out"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
if (-not $Out) { $Out = Join-Path $OutDir "vello-vector-engine.mp4" }
if (-not $Audio) {
    $Audio = Join-Path $OutDir "audio.wav"
    if (-not (Test-Path $Audio)) { python (Join-Path $SkillDir "scripts\gen_audio.py") $Audio }
}
$targetDir = if ($env:CARGO_TARGET_DIR) { $env:CARGO_TARGET_DIR } elseif ($env:VE_TOOLS_ROOT) { Join-Path $env:VE_TOOLS_ROOT "cargo-target" } else { Join-Path $ExDir "target" }
$exe = Join-Path $targetDir "release\vello-canary.exe"
if (-not (Test-Path $exe)) { & (Join-Path $PSScriptRoot "setup.ps1") }
$env:VE_OUT_MP4 = $Out
$env:VE_AUDIO_WAV = $Audio
& $exe
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "Rendered -> $Out" -ForegroundColor Green
