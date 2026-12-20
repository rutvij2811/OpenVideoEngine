param([string]$Out, [string]$Audio)
$ErrorActionPreference = "Stop"
$SkillDir = Split-Path -Parent $PSScriptRoot
$ExDir = Join-Path $SkillDir "examples"
$OutDir = Join-Path $SkillDir "out"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
if (-not $Out) { $Out = Join-Path $OutDir "godot-movie-renderer.mp4" }
if (-not $Audio) {
    $Audio = Join-Path $OutDir "audio.wav"
    if (-not (Test-Path $Audio)) { python (Join-Path $SkillDir "scripts\gen_audio.py") $Audio }
}
$toolsRoot = if ($env:VE_TOOLS_ROOT) { $env:VE_TOOLS_ROOT } else { Join-Path $SkillDir ".tools" }
$env:GODOT_BIN = (Get-ChildItem (Join-Path $toolsRoot "bin\godot") -Filter "Godot_*_console.exe" -ErrorAction SilentlyContinue | Select-Object -First 1).FullName
if (-not $env:GODOT_BIN) { throw "Godot not found. Run scripts\setup.ps1 first or set GODOT_BIN." }
$env:VE_OUT_MP4 = $Out
$env:VE_AUDIO_WAV = $Audio
python (Join-Path $ExDir "render.py")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "Rendered -> $Out" -ForegroundColor Green
