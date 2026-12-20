param([string]$Out, [string]$Audio)
$ErrorActionPreference = "Stop"
$SkillDir = Split-Path -Parent $PSScriptRoot
$ExDir = Join-Path $SkillDir "examples"
$OutDir = Join-Path $SkillDir "out"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
if (-not $Out) { $Out = Join-Path $OutDir "typst-diagram-video.mp4" }
if (-not $Audio) {
    $Audio = Join-Path $OutDir "audio.wav"
    if (-not (Test-Path $Audio)) { python (Join-Path $SkillDir "scripts\gen_audio.py") $Audio }
}
if ($env:VE_TOOLS_ROOT) {
    $env:TYPST_PACKAGE_CACHE_PATH = Join-Path $env:VE_TOOLS_ROOT "cache\typst"
    $hit = Get-ChildItem (Join-Path $env:VE_TOOLS_ROOT "bin\typst") -Recurse -Filter "typst.exe" -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($hit) { $env:TYPST_BIN = $hit.FullName }
}
$env:VE_OUT_MP4 = $Out
$env:VE_AUDIO_WAV = $Audio
python (Join-Path $ExDir "render.py")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "Rendered -> $Out" -ForegroundColor Green
