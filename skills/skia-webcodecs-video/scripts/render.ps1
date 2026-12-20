param([string]$Out, [string]$Audio)
$ErrorActionPreference = "Stop"
$SkillDir = Split-Path -Parent $PSScriptRoot
$ExDir = Join-Path $SkillDir "examples"
$OutDir = Join-Path $SkillDir "out"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
if (-not $Out) { $Out = Join-Path $OutDir "skia-webcodecs-video.mp4" }
if (-not $Audio) {
    $Audio = Join-Path $OutDir "audio.wav"
    if (-not (Test-Path $Audio)) { python (Join-Path $SkillDir "scripts\gen_audio.py") $Audio }
}

if ($env:VE_TOOLS_ROOT) {
    $env:HYPERFRAMES_EXTRACT_CACHE_DIR = Join-Path $env:VE_TOOLS_ROOT "cache\hyperframes-frames"
}
$env:VE_OUT_MP4 = $Out
$env:VE_AUDIO_WAV = $Audio
node (Join-Path $ExDir 'render.mjs')
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "Rendered -> $Out" -ForegroundColor Green
