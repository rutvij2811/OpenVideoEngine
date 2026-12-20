param([string]$Out, [string]$Audio)
$ErrorActionPreference = "Stop"
$SkillDir = Split-Path -Parent $PSScriptRoot
$ExDir = Join-Path $SkillDir "examples"
$OutDir = Join-Path $SkillDir "out"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
if (-not $Out) { $Out = Join-Path $OutDir "blender-bpy-studio.mp4" }
if (-not $Audio) {
    $Audio = Join-Path $OutDir "audio.wav"
    if (-not (Test-Path $Audio)) { python (Join-Path $SkillDir "scripts\gen_audio.py") $Audio }
}
$toolsRoot = if ($env:VE_TOOLS_ROOT) { $env:VE_TOOLS_ROOT } else { Join-Path $SkillDir ".tools" }
$bl = (Get-ChildItem (Join-Path $toolsRoot "bin\blender") -Recurse -Filter "blender.exe" -ErrorAction SilentlyContinue | Select-Object -Last 1).FullName
if (-not $bl) { throw "Blender not found. Run scripts\setup.ps1 first or set BLENDER_BIN." }
$env:BLENDER_BIN = $bl
$env:VE_OUT_MP4 = $Out
$env:VE_AUDIO_WAV = $Audio
python (Join-Path $ExDir "render.py")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "Rendered -> $Out" -ForegroundColor Green
