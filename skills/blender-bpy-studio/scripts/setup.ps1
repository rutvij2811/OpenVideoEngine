param([string]$ToolsRoot = $env:VE_TOOLS_ROOT, [string]$Version = "5.3.1")
$ErrorActionPreference = "Stop"
if (-not $ToolsRoot) { $ToolsRoot = Join-Path $PSScriptRoot "..\.tools" }
$Base = Join-Path $ToolsRoot "bin\blender"
if (Get-ChildItem $Base -Recurse -Filter "blender.exe" -ErrorAction SilentlyContinue) {
    Write-Host "Blender already installed under $Base" -ForegroundColor Green
    exit 0
}
New-Item -ItemType Directory -Force -Path $Base | Out-Null
$minor = ($Version -split '\.')[0..1] -join '.'
$url = "https://download.blender.org/release/Blender$minor/blender-$Version-windows-x64.zip"
$zip = Join-Path $Base "blender.zip"
Write-Host "Downloading Blender $Version (~400 MB) -> $Base"
Invoke-WebRequest -Uri $url -OutFile $zip -UseBasicParsing
Expand-Archive -Path $zip -DestinationPath $Base -Force
Remove-Item $zip -Force
$sub = Get-ChildItem $Base -Directory | Where-Object { $_.Name -like "blender-*" } | Select-Object -First 1
New-Item -ItemType Directory -Force -Path (Join-Path $sub.FullName "portable") | Out-Null
Write-Host "Installed portable Blender -> $($sub.FullName)" -ForegroundColor Green
