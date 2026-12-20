param(
    [string]$Scene,
    [string]$Out,
    [string]$Audio,
    [switch]$LintOnly
)
$ErrorActionPreference = "Stop"
$SkillDir = Split-Path -Parent $PSScriptRoot
$ExDir = Join-Path $SkillDir "examples"
$OutDir = Join-Path $SkillDir "out"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
if (-not $Scene) { $Scene = Join-Path $ExDir "scene.json" }
if (-not $Out) { $Out = Join-Path $OutDir "vello-dsl-video.mp4" }
if (-not $Audio) {
    $Audio = Join-Path $OutDir "audio.wav"
    if (-not (Test-Path $Audio)) {
        python (Join-Path $SkillDir "scripts\gen_audio.py") $Audio
    }
}
$targetDir = if ($env:CARGO_TARGET_DIR) { $env:CARGO_TARGET_DIR } elseif ($env:VE_TOOLS_ROOT) { Join-Path $env:VE_TOOLS_ROOT "cargo-target" } else { Join-Path $ExDir "target" }
$exe = Join-Path $targetDir "release\vello-dsl.exe"
if (-not (Test-Path $exe)) {
    & (Join-Path $PSScriptRoot "setup.ps1")
}
if ($LintOnly) {
    & $exe --scene $Scene --lint
    exit $LASTEXITCODE
}
& $exe --scene $Scene --out $Out --audio $Audio
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "Rendered -> $Out" -ForegroundColor Green
