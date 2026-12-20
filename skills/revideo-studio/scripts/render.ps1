param([string]$Out, [string]$Audio)
$ErrorActionPreference = "Stop"
$SkillDir = Split-Path -Parent $PSScriptRoot
$ExDir = Join-Path $SkillDir "examples"
$OutDir = Join-Path $SkillDir "out"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
if (-not $Out) { $Out = Join-Path $OutDir "revideo-studio.mp4" }
if (-not $Audio) {
    $Audio = Join-Path $OutDir "audio.wav"
    if (-not (Test-Path $Audio)) { python (Join-Path $SkillDir "scripts\gen_audio.py") $Audio }
}
if (-not $env:PUPPETEER_EXECUTABLE_PATH) {
    $c = "C:\Program Files\Google\Chrome\Application\chrome.exe"
    if (Test-Path $c) { $env:PUPPETEER_EXECUTABLE_PATH = $c }
}
if ($env:VE_TOOLS_ROOT) {
    $env:HYPERFRAMES_EXTRACT_CACHE_DIR = Join-Path $env:VE_TOOLS_ROOT "cache\hyperframes-frames"
}
$env:VE_OUT_MP4 = $Out
$env:VE_AUDIO_WAV = $Audio
npx --prefix $ExDir tsx (Join-Path $ExDir 'render.ts')
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "Rendered -> $Out" -ForegroundColor Green
