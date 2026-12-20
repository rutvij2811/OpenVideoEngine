param([string]$ToolsRoot = $env:VE_TOOLS_ROOT)
$ErrorActionPreference = "Stop"
if (-not $ToolsRoot) { $ToolsRoot = Join-Path $PSScriptRoot "..\.tools" }
$Dir = Join-Path $ToolsRoot "bin\godot"
if (Get-ChildItem $Dir -Filter "Godot_*_console.exe" -ErrorAction SilentlyContinue) {
    Write-Host "Godot already installed in $Dir" -ForegroundColor Green
    exit 0
}
New-Item -ItemType Directory -Force -Path $Dir | Out-Null
$rel = Invoke-RestMethod -Uri "https://api.github.com/repos/godotengine/godot/releases/latest" -Headers @{"User-Agent"="video-engine-skills"}
$asset = $rel.assets | Where-Object { $_.name -match "^Godot_v.*_win64\.exe\.zip$" } | Select-Object -First 1
$zip = Join-Path $Dir "godot.zip"
Write-Host "Downloading $($asset.name) ($([math]::Round($asset.size/1MB,1)) MB) -> $Dir"
Invoke-WebRequest -Uri $asset.browser_download_url -OutFile $zip -UseBasicParsing
Expand-Archive -Path $zip -DestinationPath $Dir -Force
Remove-Item $zip -Force
New-Item -ItemType File -Force -Path (Join-Path $Dir "_sc_") | Out-Null
Write-Host "Installed portable self-contained Godot -> $Dir" -ForegroundColor Green
