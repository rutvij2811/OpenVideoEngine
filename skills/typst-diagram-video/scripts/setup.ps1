param([string]$ToolsRoot = $env:VE_TOOLS_ROOT, [string]$Version = "0.15.1")
$ErrorActionPreference = "Stop"
if (-not $ToolsRoot) { $ToolsRoot = Join-Path $PSScriptRoot "..\.tools" }
$Dir = Join-Path $ToolsRoot "bin\typst"
if ((Get-Command typst -ErrorAction SilentlyContinue) -or (Get-ChildItem $Dir -Recurse -Filter "typst.exe" -ErrorAction SilentlyContinue)) {
    Write-Host "Typst already available!" -ForegroundColor Green
    exit 0
}
New-Item -ItemType Directory -Force -Path $Dir | Out-Null
$url = "https://github.com/typst/typst/releases/download/v$Version/typst-x86_64-pc-windows-msvc.zip"
$zip = Join-Path $Dir "typst.zip"
Invoke-WebRequest -Uri $url -OutFile $zip -UseBasicParsing
Expand-Archive -Path $zip -DestinationPath $Dir -Force
Remove-Item $zip -Force
Write-Host "Installed Typst $Version -> $Dir" -ForegroundColor Green
