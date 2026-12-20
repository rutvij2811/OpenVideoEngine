param([string]$Out, [string]$Audio)
$ErrorActionPreference = "Stop"
$SkillDir = Split-Path -Parent $PSScriptRoot
$ExDir = Join-Path $SkillDir "examples"
$OutDir = Join-Path $SkillDir "out"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
if (-not $Out) { $Out = Join-Path $OutDir "taichi-physics-reel.mp4" }
if (-not $Audio) {
    $Audio = Join-Path $OutDir "audio.wav"
    if (-not (Test-Path $Audio)) { python (Join-Path $SkillDir "scripts\gen_audio.py") $Audio }
}
if ($env:VE_TOOLS_ROOT) {
    $env:TI_OFFLINE_CACHE_FILE_PATH = Join-Path $env:VE_TOOLS_ROOT "cache\taichi"
    New-Item -ItemType Directory -Force -Path $env:TI_OFFLINE_CACHE_FILE_PATH | Out-Null
}
$env:VE_OUT_MP4 = $Out
$env:VE_AUDIO_WAV = $Audio
& (Join-Path $ExDir ".venv\Scripts\python.exe") (Join-Path $ExDir "render.py")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "Rendered -> $Out" -ForegroundColor Green
